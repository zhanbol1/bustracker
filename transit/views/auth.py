from django.contrib import messages
from django.contrib.auth import login
from django.db import IntegrityError, transaction
from django.shortcuts import redirect, render
from django.urls import reverse
from django.utils.html import format_html

from ..forms import SignUpForm


def signup(request):
    form = SignUpForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        try:
            with transaction.atomic():
                user = form.save()
        except IntegrityError:
            # two submissions at once (a double click): the other one created the account a moment ago
            form.add_error("username", format_html(
                'This username was just taken. If you pressed "Create account" twice, your account was created: '
                '<a href="{}">log in</a>.', reverse("login")))
            return render(request, "registration/signup.html", {"form": form})
        login(request, user)
        messages.success(request, "Welcome! You can now add marks.")
        return redirect("map")
    return render(request, "registration/signup.html", {"form": form})
