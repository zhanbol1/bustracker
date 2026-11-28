"""Mark category admin pages: list, create, edit, delete. Staff only."""
from django.contrib import messages
from django.contrib.auth.decorators import user_passes_test
from django.db.models import Count
from django.shortcuts import get_object_or_404, redirect, render

from ..forms import MarkCategoryForm
from ..models import MarkCategory

staff_required = user_passes_test(lambda u: u.is_staff)


@staff_required
def category_list(request):
    categories = MarkCategory.objects.annotate(mark_count=Count("marks"))
    return render(request, "transit/category_list.html", {"categories": categories})


@staff_required
def category_edit(request, pk=None):
    category = get_object_or_404(MarkCategory, pk=pk) if pk else MarkCategory()
    form = MarkCategoryForm(request.POST or None, instance=category)
    if request.method == "POST" and form.is_valid():
        category = form.save()
        messages.success(request, f"Category {category} saved.")
        return redirect("category_list")
    return render(request, "transit/category_form.html", {
        "form": form, "category": category,
        "title": f"Edit category {category.name}" if pk else "New category",
    })
