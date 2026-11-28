"""Tanıtım sayfası için temel görünüm."""
from django.shortcuts import render


def home(request):
    return render(request, "core/home.html")
