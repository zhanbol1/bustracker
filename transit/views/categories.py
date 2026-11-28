"""Mark category admin pages: list, create, edit, delete. Staff only."""
from django.contrib import messages
from django.contrib.auth.decorators import user_passes_test
from django.db.models import Count, ProtectedError
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse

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
        "form": form, "category": category, "mark_count": category.marks.count() if pk else 0,
        "title": f"Edit category {category.name}" if pk else "New category",
    })


def _in_use_message(category, count):
    return (f"Can't delete {category}: {count} mark{'s' if count != 1 else ''} still use it. "
            "Move those marks to another category or delete them first.")


@staff_required
def category_delete(request, pk):
    category = get_object_or_404(MarkCategory, pk=pk)
    # Mark.category is on_delete=PROTECT, so explain instead of failing
    in_use = category.marks.count()
    if in_use:
        messages.error(request, _in_use_message(category, in_use))
        return redirect("category_update", pk=pk)
    if request.method == "POST":
        try:
            category.delete()
        except ProtectedError:  # a mark was added after the confirmation page was shown
            messages.error(request, _in_use_message(category, category.marks.count()))
            return redirect("category_update", pk=pk)
        messages.success(request, f"Category {category} deleted.")
        return redirect("category_list")
    return render(request, "transit/confirm_delete.html",
                  {"obj": category, "cancel_url": reverse("category_update", args=[pk])})
