from django.contrib.auth.forms import UserCreationForm
from django.shortcuts import render, redirect


def registration(request):
    form = UserCreationForm(request.POST or None)
    if form.is_valid():
        form.save()
        return redirect('login')
    return render(request, 'registration/registration_form.html', {'form': form})
