from datetime import date
from decimal import Decimal, InvalidOperation
import secrets
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.http import Http404
from django.db.models import Q, Sum
from django.db.models.deletion import ProtectedError
from django.urls import reverse
from django.shortcuts import get_object_or_404, redirect, render
from django.forms import modelformset_factory
from .forms import ProjectForm, ItemForm, MovementForm
from .models import Project, FinancialItem, FinancialMovement

def visible_projects(user, active=None):
    projects = Project.objects.all()
    if not user.is_superuser: projects = projects.filter(Q(members=user) | Q(owner=user))
    if active is not None: projects = projects.filter(is_active=active)
    return projects.distinct()

def can_manage_project(user, project):
    return user.is_superuser or project.owner_id == user.pk

def parse_date(value):
    try: return date.fromisoformat(value) if value else None
    except ValueError: return None

@login_required
def dashboard(request):
    projects = visible_projects(request.user, True)
    project = projects.filter(pk=request.GET.get("project")).first() if request.GET.get("project") else projects.first()
    start, end = parse_date(request.GET.get("start")), parse_date(request.GET.get("end"))
    period = project.totals(start, end) if project else {"income": Decimal("0"), "expense": Decimal("0"), "net": Decimal("0")}
    recent_movements = movement_queryset(request.user).filter(item__project=project).order_by("-movement_date", "-created_at")[:5] if project else []
    item_type = request.GET.get("item_type", "")
    item_search = request.GET.get("item_search", "").strip()
    items = project.items.filter(is_active=True).annotate(dashboard_actual=Sum("movements__amount")) if project else []
    transfer_items = []
    dashboard_budget_remaining = Decimal("0.00")
    if project:
        transfer_items = list(
            project.items.filter(is_active=True, kind=FinancialItem.EXPENSE)
            .annotate(dashboard_actual=Sum("movements__amount"))
            .order_by("name")
        )
        for transfer_item in transfer_items:
            transfer_item.dashboard_actual = transfer_item.dashboard_actual or Decimal("0.00")
            transfer_item.dashboard_available_cents = int(transfer_item.available * 100)
        dashboard_budget_remaining = sum(
            (max(item.available, Decimal("0.00")) for item in transfer_items),
            Decimal("0.00"),
        )
        transfer_token = secrets.token_urlsafe(24)
        request.session["budget_transfer_token"] = transfer_token
        if item_type in (FinancialItem.INCOME, FinancialItem.EXPENSE):
            items = items.filter(kind=item_type)
        else:
            item_type = ""
        if item_search:
            items = items.filter(name__icontains=item_search)
        items = list(items)
        for item in items:
            item.dashboard_actual = item.dashboard_actual or Decimal("0.00")
        expenses = sorted(
            (item for item in items if item.kind == FinancialItem.EXPENSE),
            key=lambda item: (-item.available, item.name.casefold()),
        )
        incomes = sorted(
            (item for item in items if item.kind == FinancialItem.INCOME),
            key=lambda item: (-item.pending, item.name.casefold()),
        )
    else:
        expenses, incomes = [], []
    expense_totals = {
        "planned": sum((item.planned_amount or Decimal("0.00") for item in expenses), Decimal("0.00")),
        "actual": sum((item.actual for item in expenses), Decimal("0.00")),
        "available": sum((item.available for item in expenses if item.planned_amount is not None), Decimal("0.00")),
    }
    income_totals = {
        "planned": sum((item.planned_amount or Decimal("0.00") for item in incomes), Decimal("0.00")),
        "actual": sum((item.actual for item in incomes), Decimal("0.00")),
        "pending": sum((item.pending for item in incomes if item.planned_amount is not None), Decimal("0.00")),
    }
    return render(request, "finances/dashboard.html", {"projects": projects, "project": project, "period": period, "items": items, "expenses": expenses, "incomes": incomes, "expense_totals": expense_totals, "income_totals": income_totals, "recent_movements": recent_movements, "start": start, "end": end, "item_type": item_type, "item_search": item_search, "transfer_items": transfer_items, "dashboard_budget_remaining": dashboard_budget_remaining, "transfer_token": transfer_token if project else ""})

@login_required
def transfer_budget(request, project_id):
    project = get_object_or_404(visible_projects(request.user, True), pk=project_id)
    dashboard_url = f"{reverse('dashboard')}?project={project.pk}"
    if request.method != "POST":
        return redirect(dashboard_url)

    submitted_token = request.POST.get("transfer_token", "")
    expected_token = request.session.pop("budget_transfer_token", "")
    request.session.modified = True
    if not submitted_token or submitted_token != expected_token:
        messages.error(request, "Esta transferencia ya fue enviada o el formulario venció. Revisa los saldos y vuelve a intentarlo.")
        return redirect(dashboard_url + "&transfer=1")

    try:
        source_id = int(request.POST.get("source_item", ""))
        target_id = int(request.POST.get("target_item", ""))
    except (TypeError, ValueError):
        messages.error(request, "Selecciona los ítems de origen y destino.")
        return redirect(dashboard_url + "&transfer=1")

    raw_amount = request.POST.get("amount", "").strip().replace(",", ".")
    try:
        amount = Decimal(raw_amount)
    except (InvalidOperation, ValueError):
        messages.error(request, "Ingresa un valor válido para transferir.")
        return redirect(dashboard_url + "&transfer=1")
    if not amount.is_finite() or amount <= 0 or amount.as_tuple().exponent < -2 or amount > Decimal("9999999999.99"):
        messages.error(request, "El valor debe ser mayor que cero y tener máximo dos decimales.")
        return redirect(dashboard_url + "&transfer=1")
    if source_id == target_id:
        messages.error(request, "El ítem de origen y el de destino deben ser diferentes.")
        return redirect(dashboard_url + "&transfer=1")

    expense_items = FinancialItem.objects.filter(
        project=project, is_active=True, kind=FinancialItem.EXPENSE
    )
    with transaction.atomic():
        locked_items = {
            item.pk: item
            for item in expense_items.select_for_update().filter(pk__in=sorted([source_id, target_id])).order_by("pk")
        }
        source = locked_items.get(source_id)
        target = locked_items.get(target_id)
        if source is None or target is None:
            messages.error(request, "Selecciona dos ítems de gasto activos de este proyecto.")
            return redirect(dashboard_url + "&transfer=1")
        source_available = (source.planned_amount or Decimal("0.00")) - source.actual
        if amount > max(source_available, Decimal("0.00")):
            messages.error(request, "El valor supera el saldo disponible del ítem de origen.")
            return redirect(dashboard_url + "&transfer=1")
        target_budget = (target.planned_amount or Decimal("0.00")) + amount
        if target_budget > Decimal("9999999999.99"):
            messages.error(request, "El presupuesto del ítem de destino supera el límite permitido.")
            return redirect(dashboard_url + "&transfer=1")
        source.planned_amount -= amount
        target.planned_amount = target_budget
        source.save(update_fields=["planned_amount", "updated_at"])
        target.save(update_fields=["planned_amount", "updated_at"])

    messages.success(request, "Transferencia de saldo realizada.")
    return redirect(dashboard_url)

@login_required
def balance_distribution(request, project_id):
    project = get_object_or_404(visible_projects(request.user, True), pk=project_id)
    items = list(project.items.all())
    errors = []
    allocations = {item.pk: item.balance_allocation for item in items}

    if request.method == "POST":
        submitted = {}
        for item in items:
            raw = request.POST.get("item_" + str(item.pk), "0").strip().replace(",", ".")
            try:
                amount = Decimal(raw)
            except InvalidOperation:
                errors.append(f"Ingresa un valor válido para «{item.name}».")
                continue
            if not amount.is_finite() or amount < 0 or amount > Decimal("9999999999.99") or amount.as_tuple().exponent < -2:
                errors.append(f"El valor para «{item.name}» debe ser positivo y tener máximo dos decimales.")
                continue
            submitted[item.pk] = amount

        total = sum(submitted.values(), Decimal("0.00"))
        if project.current_balance >= 0 and total > project.current_balance:
            errors.append("La distribución supera el saldo actual del proyecto.")
        if not errors and len(submitted) == len(items):
            for item in items:
                item.balance_allocation = submitted[item.pk]
                item.save(update_fields=["balance_allocation"])
            messages.success(request, "Distribución del saldo guardada.")
            return redirect("balance_distribution", project_id=project.pk)
        allocations.update(submitted)
        for item in items:
            if item.pk in submitted:
                item.balance_allocation = submitted[item.pk]

    total_allocated = sum(allocations.values(), Decimal("0.00"))
    return render(request, "finances/balance_distribution.html", {
        "project": project, "items": items, "allocations": allocations,
        "total_allocated": total_allocated,
        "unallocated": project.current_balance - total_allocated, "errors": errors,
    })

@login_required
def projects(request):
    return render(request, "finances/projects.html", {"projects": visible_projects(request.user)})

@login_required
def project_create(request):
    form = ProjectForm(request.POST or None, user=request.user)
    if form.is_valid():
        project = form.save(commit=False)
        project.owner = request.user
        project.save()
        form.save_m2m()
        project.members.add(request.user)
        messages.success(request, "Proyecto creado.")
        return redirect("dashboard")
    return render(request, "finances/form.html", {"form": form, "title": "Nuevo proyecto"})

@login_required
def project_edit(request, project_id):
    project = get_object_or_404(visible_projects(request.user), pk=project_id)
    if not can_manage_project(request.user, project):
        raise Http404
    form = ProjectForm(request.POST or None, instance=project, user=request.user)
    if form.is_valid():
        form.save()
        if project.owner_id:
            project.members.add(project.owner_id)
        messages.success(request, "Proyecto actualizado.")
        return redirect("projects")
    return render(request, "finances/form.html", {"form": form, "title": "Editar proyecto"})

@login_required
def project_archive(request, project_id):
    project = get_object_or_404(visible_projects(request.user), pk=project_id)
    if not can_manage_project(request.user, project):
        raise Http404
    if request.method == "POST":
        project.is_active = False
        project.save(update_fields=["is_active", "updated_at"])
        messages.success(request, "Proyecto archivado.")
    return redirect("projects")

@login_required
def item_create(request):
    form = ItemForm(request.POST or None, user=request.user)
    if form.is_valid():
        item = form.save()
        messages.success(request, "Ítem creado.")
        return redirect(f"{reverse('dashboard')}?project={item.project_id}")
    return render(request, "finances/form.html", {"form": form, "title": "Nuevo ítem", "icon_choices": FinancialItem._meta.get_field("icon").choices})

@login_required
def item_edit(request, item_id):
    item = get_object_or_404(FinancialItem, pk=item_id, project__in=visible_projects(request.user))
    return_to_detail = (request.GET.get("return_to") or request.POST.get("return_to")) == "item_detail"
    return_url = reverse("item_detail", args=[item.pk]) if return_to_detail else f"{reverse('dashboard')}?project={item.project_id}"
    form = ItemForm(request.POST or None, instance=item, user=request.user)
    if form.is_valid():
        form.save()
        messages.success(request, "Ítem actualizado.")
        return redirect(return_url)
    return render(request, "finances/form.html", {"form": form, "title": "Editar ítem", "icon_choices": FinancialItem._meta.get_field("icon").choices, "return_to": "item_detail" if return_to_detail else "", "return_url": return_url})

@login_required
def item_detail(request, item_id):
    item = get_object_or_404(
        FinancialItem.objects.select_related("project").filter(project__in=visible_projects(request.user)),
        pk=item_id,
    )
    chronological = list(movement_queryset(request.user).filter(item=item).order_by("movement_date", "created_at", "pk"))
    running = item.planned_amount if item.planned_amount is not None else Decimal("0.00")
    for movement in chronological:
        if item.planned_amount is None and item.kind == FinancialItem.INCOME:
            running += movement.amount
        else:
            running -= movement.amount
        movement.balance_after = running
    movements = list(reversed(chronological))
    return render(request, "finances/item_detail.html", {
        "item": item, "project": item.project, "movements": movements,
        "total_movements": item.actual, "current_item_balance": running,
    })

@login_required
def item_archive(request, item_id):
    item = get_object_or_404(FinancialItem, pk=item_id, project__in=visible_projects(request.user))
    if request.method == "POST":
        item.is_active = False
        item.save(update_fields=["is_active", "updated_at"])
        messages.success(request, "Ítem desactivado.")
    return redirect("dashboard")

@login_required
def item_delete(request, item_id):
    item = get_object_or_404(
        FinancialItem.objects.select_related("project").filter(project__in=visible_projects(request.user)),
        pk=item_id,
    )
    return_url = f"{reverse('dashboard')}?project={item.project_id}"
    has_movements = item.movements.exists()
    if request.method == "POST":
        if has_movements:
            messages.error(request, "No se puede eliminar este ítem porque tiene movimientos. El historial financiero debe conservarse.")
            return redirect("item_detail", item_id=item.pk)
        item_name = item.name
        try:
            item.delete()
        except ProtectedError:
            messages.error(request, "No se puede eliminar este ítem porque tiene movimientos asociados.")
            return redirect("item_detail", item_id=item.pk)
        messages.success(request, f"Ítem «{item_name}» eliminado.")
        return redirect(return_url)
    return render(request, "finances/confirm_delete_item.html", {
        "item": item, "has_movements": has_movements, "return_url": return_url,
    })

def movement_queryset(user):
    movements = FinancialMovement.objects.select_related("item", "item__project", "created_by")
    if not user.is_superuser: movements = movements.filter(Q(item__project__members=user) | Q(item__project__owner=user))
    return movements.distinct()

@login_required
def movements(request):
    qs = movement_queryset(request.user)
    project_id = request.GET.get("project")
    if project_id: qs = qs.filter(item__project_id=project_id)
    items = FinancialItem.objects.filter(is_active=True, project__is_active=True)
    if not request.user.is_superuser: items = items.filter(Q(project__members=request.user) | Q(project__owner=request.user))
    if project_id: items = items.filter(project_id=project_id)
    items = items.distinct().select_related("project").order_by("project__name", "name")
    selected_item = items.filter(pk=request.GET.get("item")).first() if request.GET.get("item") else None
    if selected_item: qs = qs.filter(item_id=selected_item.pk)
    start, end = parse_date(request.GET.get("start")), parse_date(request.GET.get("end"))
    if start: qs = qs.filter(movement_date__gte=start)
    if end: qs = qs.filter(movement_date__lte=end)
    term = request.GET.get("q", "").strip()
    if term: qs = qs.filter(Q(description__icontains=term) | Q(item__name__icontains=term))
    return render(request, "finances/movements.html", {"movements": qs[:200], "projects": visible_projects(request.user), "items": items, "selected_item": selected_item, "selected_project": project_id, "start": start, "end": end, "term": term})

@login_required
def movement_create(request):
    selected_item_id = request.GET.get("item") or request.POST.get("prefill_item")
    selected_item = None
    if selected_item_id:
        selected_item = get_object_or_404(
            FinancialItem.objects.select_related("project").filter(
                project__in=visible_projects(request.user, True), is_active=True
            ),
            pk=selected_item_id,
        )
    return_to_detail = (request.GET.get("return_to") or request.POST.get("return_to")) == "item_detail"
    return_url = reverse("item_detail", args=[selected_item.pk]) if return_to_detail and selected_item else (
        f"{reverse('dashboard')}?project={selected_item.project_id}" if selected_item else reverse("movements")
    )
    initial = [{"item": selected_item.pk}] if selected_item else []
    movement_formset = modelformset_factory(
        FinancialMovement, form=MovementForm, extra=1, can_delete=True,
        max_num=30, validate_max=True, absolute_max=50,
    )
    formset = movement_formset(
        request.POST or None,
        queryset=FinancialMovement.objects.none(),
        form_kwargs={"user": request.user},
        initial=initial,
    )
    formset_error = None
    if request.method == "POST" and formset.is_valid():
        movements_to_save = formset.save(commit=False)
        if not movements_to_save:
            formset_error = "Completa al menos una fila antes de guardar."
        else:
            with transaction.atomic():
                for movement in movements_to_save:
                    movement.created_by = request.user
                    movement.save()
            messages.success(request, f"Se registraron {len(movements_to_save)} movimientos.")
            return redirect(return_url)
    return render(request, "finances/movement_bulk_form.html", {
        "formset": formset, "formset_error": formset_error,
        "title": "Registrar movimientos", "selected_item": selected_item,
        "return_url": return_url, "return_to": "item_detail" if return_to_detail else "",
    })

@login_required
def movement_edit(request, movement_id):
    movement = get_object_or_404(movement_queryset(request.user), pk=movement_id)
    return_to_detail = (request.GET.get("return_to") or request.POST.get("return_to")) == "item_detail"
    return_url = reverse("item_detail", args=[movement.item_id]) if return_to_detail else reverse("movements")
    form = MovementForm(request.POST or None, instance=movement, user=request.user)
    if form.is_valid():
        form.save()
        messages.success(request, "Movimiento actualizado.")
        return redirect(return_url)
    return render(request, "finances/form.html", {"form": form, "title": "Editar movimiento", "return_to": "item_detail" if return_to_detail else "", "return_url": return_url})

@login_required
def movement_delete(request, movement_id):
    movement = get_object_or_404(movement_queryset(request.user), pk=movement_id)
    return_to_detail = (request.GET.get("return_to") or request.POST.get("return_to")) == "item_detail"
    return_url = reverse("item_detail", args=[movement.item_id]) if return_to_detail else reverse("movements")
    if request.method == "POST":
        movement.delete()
        messages.success(request, "Movimiento eliminado.")
        return redirect(return_url)
    return render(request, "finances/confirm_delete.html", {"object": movement, "return_to": "item_detail" if return_to_detail else "", "return_url": return_url})
