from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from .forms import FORMSETS, OrderForm
from .models import Estimate
from .services.estimates import create_estimate
from .services.pdf import render_pdf
from .services.spec import Spec, SpecError


@login_required
def estimate_list(request):
    query = request.GET.get("q", "").strip()
    estimates = Estimate.objects.all()
    if query:
        estimates = estimates.filter(customer__icontains=query)
    page = Paginator(estimates, 20).get_page(request.GET.get("page"))
    return render(request, "estimates/list.html", {"page": page, "query": query})


@login_required
def estimate_create(request):
    data = request.POST if request.method == "POST" else None
    order = OrderForm(data)
    formsets = {key: (title, cls(data, prefix=key)) for key, (title, cls) in FORMSETS.items()}

    if data is not None:
        # список, а не генератор: ошибки нужны сразу по всем формам
        valid = [order.is_valid()] + [fs.is_valid() for _, fs in formsets.values()]
        if all(valid):
            payload = {
                key: [form.cleaned_data for form in fs if form.has_changed()]
                for key, (_, fs) in formsets.items()
            }
            payload |= {k: order.cleaned_data[k] for k in ("delivery", "discount")}
            try:
                estimate = create_estimate(Spec.from_dict(payload), order.cleaned_data["customer"])
            except SpecError as error:
                order.add_error(None, str(error))
            else:
                messages.success(request, "Смета создана")
                return redirect("estimates:detail", pk=estimate.pk)

    context = {"order": order, "formsets": formsets.values()}
    return render(request, "estimates/create.html", context)


@login_required
def estimate_detail(request, pk):
    estimate = get_object_or_404(Estimate.objects.prefetch_related("lines"), pk=pk)
    return render(request, "estimates/detail.html", {"estimate": estimate})


@login_required
def estimate_pdf(request, pk):
    estimate = get_object_or_404(Estimate, pk=pk)
    response = HttpResponse(render_pdf(estimate), content_type="application/pdf")
    response["Content-Disposition"] = f'attachment; filename="estimate-{estimate.pk}.pdf"'
    return response


@login_required
@require_POST
def estimate_delete(request, pk):
    get_object_or_404(Estimate, pk=pk).delete()
    messages.success(request, "Смета удалена")
    return redirect("estimates:list")
