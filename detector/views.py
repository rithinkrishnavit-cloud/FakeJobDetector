import requests

from django.conf import settings
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.models import User
from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from detector.ml.predict import predict_job, extract_details
from .models import JobCheckHistory, BookmarkedJob


def _normalize_apply_link(raw_url):
    if not raw_url:
        return ""

    url = str(raw_url).strip()
    if url.lower() == "not found":
        return ""

    url = url.rstrip(").,;\"'[]>")
    lower = url.lower()

    blocked = ["whatsapp.com", "wa.me", "api.whatsapp.com", "t.me", "telegram.me"]
    if any(b in lower for b in blocked):
        return ""

    if lower.startswith("http://") or lower.startswith("https://"):
        return url
    if lower.startswith("www."):
        return "https://" + url

    return ""


def fetch_similar_jobs(description):
    url = "https://api.adzuna.com/v1/api/jobs/in/search/1"

    params = {
        "app_id": settings.ADZUNA_APP_ID,
        "app_key": settings.ADZUNA_APP_KEY,
        "what": description,
        "results_per_page": 5,
    }

    if not params["app_id"] or not params["app_key"]:
        print("Adzuna API Error: Missing ADZUNA_APP_ID/ADZUNA_APP_KEY")
        return []

    try:
        response = requests.get(url, params=params, timeout=5)
    except requests.RequestException as e:
        print("Adzuna API Error: Request failed:", e)
        return []

    if response.status_code != 200:
        snippet = (response.text or "").strip()[:200]
        print(f"Adzuna API Error: HTTP {response.status_code}. {snippet}")
        return []

    content_type = response.headers.get("Content-Type", "")
    if "application/json" not in content_type.lower():
        snippet = (response.text or "").strip()[:200]
        print(f"Adzuna API Error: Non-JSON response ({content_type}). {snippet}")
        return []

    try:
        data = response.json()
    except ValueError as e:
        print("Adzuna API Error: Invalid JSON:", e)
        return []

    jobs = []

    for job in data.get("results", [])[:5]:
        jobs.append(
            {
                "title": job.get("title"),
                "company": job.get("company", {}).get("display_name"),
                "location": job.get("location", {}).get("display_name"),
                "url": job.get("redirect_url"),
                "description": job.get("description"),
                "salary_min": job.get("salary_min"),
                "salary_max": job.get("salary_max"),
            }
        )

    return jobs


def _run_prediction_and_render(request, job_text):
    # Prediction
    try:
        result, risk_score, reasons, details = predict_job(job_text)
    except FileNotFoundError:
        messages.error(request, "Model files not found. Please train the model first.")
        return redirect("home")
    except Exception:
        messages.error(request, "Prediction failed. Please try again later.")
        return redirect("home")

    # Invalid input handling (random text / too short)
    if result == "Invalid Input":
        messages.error(request, reasons[0])  # show first reason
        return redirect("home")

    JobCheckHistory.objects.create(
        user=request.user,
        job_text=job_text,
        result=result,
        risk_score=risk_score,
    )

    apply_link = _normalize_apply_link(details.get("website"))
    query = (job_text.split("\n")[0] or "").strip()[:50]
    print("Adzuna Query:", query)
    jobs = fetch_similar_jobs(query)
    print("Jobs Returned:", len(jobs))

    request.session["result_context"] = {
        "result": result,
        "risk_score": risk_score,
        "reasons": reasons,
        "details": details,
        "job_text": job_text,
        "apply_link": apply_link,
    }

    # Show proper result page
    return render(
        request,
        "detector/result.html",
        {
            "result": result,
            "risk_score": risk_score,
            "reasons": reasons,
            "details": details,
            "job_text": job_text,
            "apply_link": apply_link,
            "jobs": jobs,
            "manual_query": "",
        },
    )

# LOGIN
def login_page(request):
    if request.method == "POST":
        email = (request.POST.get("email") or "").strip().lower()
        password = request.POST.get("password") or ""
        user = authenticate(username=email, password=password)

        if user is not None:
            login(request, user)
            return redirect("home")
        else:
            messages.error(request, "Invalid email or password")

    return render(request, "detector/login.html")


# REGISTER
def register_page(request):
    if request.method == "POST":
        name = (request.POST.get("name") or "").strip()
        email = (request.POST.get("email") or "").strip().lower()
        password = request.POST.get("password") or ""

        if User.objects.filter(username__iexact=email).exists():
            messages.error(request, "Email already registered!")
            return render(request, "detector/register.html")

        try:
            validate_password(password)
        except ValidationError as exc:
            for msg in exc.messages:
                messages.error(request, msg)
            return render(request, "detector/register.html")

        User.objects.create_user(
            username=email,
            email=email,
            password=password,
            first_name=name,
        )

        messages.success(request, "Account created successfully!")
        return redirect("login")

    return render(request, "detector/register.html")


# HOME PAGE
@login_required(login_url="login")
def home_page(request):
    return render(request, "detector/home_page.html")


# LOGOUT
def logout_view(request):
    logout(request)
    return redirect("login")


# RESULT PAGE
@login_required(login_url="login")
def result_page(request):

    if request.method == "POST":
        job_text = (request.POST.get("job_post") or "").strip()

        # Empty textarea check
        if not job_text:
            messages.error(request, "Please paste a job post before checking!")
            return redirect("home")

        return _run_prediction_and_render(request, job_text)

    return redirect("home")


# MANUAL JOB SEARCH
@login_required(login_url="login")
def manual_job_search(request):
    if request.method != "POST":
        return redirect("home")

    context = request.session.get("result_context")
    if not context:
        messages.error(request, "Please check a job first.")
        return redirect("home")

    query = (request.POST.get("search_query") or "").strip()
    jobs = fetch_similar_jobs(query) if query else []

    return render(
        request,
        "detector/result.html",
        {
            "result": context.get("result"),
            "risk_score": context.get("risk_score"),
            "reasons": context.get("reasons", []),
            "details": context.get("details", {}),
            "job_text": context.get("job_text", ""),
            "apply_link": context.get("apply_link", ""),
            "jobs": jobs,
            "manual_query": query,
        },
    )


# PROFILE PAGE
@login_required(login_url="login")
def profile_page(request):
    bookmarks = list(
        BookmarkedJob.objects.filter(user=request.user).order_by("-saved_at")
    )
    history = JobCheckHistory.objects.filter(user=request.user).order_by("-created_at")

    recent_by_text = {}
    if bookmarks:
        texts = [b.job_text for b in bookmarks]
        for item in (
            JobCheckHistory.objects.filter(user=request.user, job_text__in=texts)
            .order_by("-created_at")
        ):
            if item.job_text not in recent_by_text:
                recent_by_text[item.job_text] = item

    for item in bookmarks:
        details = extract_details(item.job_text or "")
        item.apply_link = _normalize_apply_link(details.get("website"))
        recent = recent_by_text.get(item.job_text)
        item.latest_score = recent.risk_score if recent else 0

    return render(
        request,
        "detector/profile.html",
        {
            "bookmarks": bookmarks,
            "history": history,
        },
    )


# BOOKMARK JOB
@login_required(login_url="login")
def bookmark_job(request):
    if request.method != "POST":
        return redirect("profile")

    job_text = (request.POST.get("job_text") or "").strip()
    if not job_text:
        return redirect("profile")

    BookmarkedJob.objects.get_or_create(
        user=request.user,
        job_text=job_text,
    )

    return redirect("profile")


# RECHECK BOOKMARK
@login_required(login_url="login")
def recheck_bookmark(request, bookmark_id):
    if request.method != "POST":
        return redirect("profile")

    bookmark = get_object_or_404(BookmarkedJob, id=bookmark_id, user=request.user)
    job_text = (bookmark.job_text or "").strip()
    if not job_text:
        return redirect("profile")

    return _run_prediction_and_render(request, job_text)


# DELETE BOOKMARK
@login_required(login_url="login")
def delete_bookmark(request, bookmark_id):
    if request.method != "POST":
        return redirect("profile")

    bookmark = get_object_or_404(BookmarkedJob, id=bookmark_id, user=request.user)
    bookmark.delete()
    return redirect("profile")
