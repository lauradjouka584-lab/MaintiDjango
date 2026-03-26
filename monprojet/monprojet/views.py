from django.shortcuts import render

def home(request):
    return render(request, 'home.html')

def propos(request):
    return render(request, 'propos.html')