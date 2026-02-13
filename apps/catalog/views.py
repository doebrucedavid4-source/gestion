from __future__ import annotations

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render

from apps.circulation.services import (
    CirculationError,
    creer_reservation,
)

from .models import Categorie, Livre
from rapidfuzz import fuzz, process


def livre_list(request):
    qs = Livre.objects.all().select_related("categorie").prefetch_related("auteurs")

    q = (request.GET.get("q") or "").strip()
    fuzzy_used = False
    if q:
        qs = qs.filter(Q(titre__icontains=q) | Q(auteurs__nom__icontains=q) | Q(categorie__nom__icontains=q)).distinct()
        if not qs.exists():
            all_books = list(
                Livre.objects.all()
                .select_related("categorie")
                .prefetch_related("auteurs")
            )
            choices = {}
            for livre in all_books:
                parts = [livre.titre]
                if livre.categorie:
                    parts.append(livre.categorie.nom)
                auteurs = [a.nom for a in livre.auteurs.all()]
                if auteurs:
                    parts.append(" ".join(auteurs))
                choices[str(livre.id)] = " ".join(parts)

            matches = process.extract(
                q,
                choices,
                scorer=fuzz.WRatio,
                limit=30,
            )
            ids = [int(m[2]) for m in matches if m[1] >= 60]
            if ids:
                fuzzy_used = True
                qs = Livre.objects.filter(id__in=ids).select_related("categorie").prefetch_related("auteurs")

    categorie_id = (request.GET.get("categorie") or "").strip()
    if categorie_id.isdigit():
        qs = qs.filter(categorie_id=int(categorie_id))

    qs = qs.order_by("titre", "id")
    paginator = Paginator(qs, 12)
    page_obj = paginator.get_page(request.GET.get("page"))

    categories = Categorie.objects.order_by("nom")
    return render(
        request,
        "catalog/livre_list.html",
        {"page_obj": page_obj, "q": q, "categories": categories, "categorie_id": categorie_id, "fuzzy_used": fuzzy_used},
    )


def livre_detail(request, pk: int):
    livre = get_object_or_404(Livre.objects.select_related("categorie").prefetch_related("auteurs", "exemplaires"), pk=pk)
    return render(request, "catalog/livre_detail.html", {"livre": livre})


@login_required
def livre_reserver(request, pk: int):
    if request.method != "POST":
        return redirect("catalog:livre_detail", pk=pk)

    livre = get_object_or_404(Livre.objects.prefetch_related("exemplaires"), pk=pk)
    try:
        creer_reservation(livre=livre, adherent=request.user)
    except CirculationError as exc:
        messages.error(request, str(exc))
        return redirect("catalog:livre_detail", pk=pk)

    messages.success(request, "Demande envoyée. Le bibliothécaire validera et te préviendra.")
    return redirect("me:reservations")
