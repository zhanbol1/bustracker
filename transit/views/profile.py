from django.contrib.auth.decorators import login_required
from django.shortcuts import render

from ..services import MarkService


@login_required
def profile(request):
    user = request.user
    bus = getattr(user, "bus", None)  # set by Bus.driver; missing for non-drivers
    return render(request, "transit/profile.html", {
        "mark_count": user.marks.count(),
        "marks_left_today": MarkService(user).marks_left_today(),
        "daily_limit": MarkService.DAILY_LIMIT,
        "bus": bus,
        "last_position": bus.positions.first() if bus else None,
    })
