
# url map your app
from django.urls import path
from .import views # function that return pages like: login_page, home_page, etc...

# this list contains all url routes
urlpatterns = [
    # this is first open page. user visit login page(default home page)
    path("", views.login_page, name="login"),  # name="login" = helps in templates
    path("login/", views.login_page, name="login"),
    path("register/", views.register_page, name="register"), 
    path("home/", views.home_page, name="home"),
    path("logout/", views.logout_view, name="logout"),
    path("result/", views.result_page, name="result"),
    path("result/manual-search/", views.manual_job_search, name="manual_job_search"),
    path("profile/", views.profile_page, name="profile"),
    path("bookmark/", views.bookmark_job, name="bookmark"),
    path("bookmark/recheck/<int:bookmark_id>/", views.recheck_bookmark, name="recheck_bookmark"),
    path("bookmark/delete/<int:bookmark_id>/", views.delete_bookmark, name="delete_bookmark"),
] 
