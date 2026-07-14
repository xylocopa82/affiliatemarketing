from django.urls import path
from . import views

urlpatterns = [
    path("", views.home, name="home"),
    path("go/<slug:product_slug>/", views.affiliate_redirect, name="affiliate_redirect"),
    path("blog/", views.blog_list, name="blog_list"),
    path("blog/<slug:slug>/", views.blog_detail, name="blog_detail"),
    path("jobs/", views.job_list, name="job_list"),
    path("jobs/applications/<int:pk>/resume/", views.job_application_resume, name="job_application_resume"),
    path("jobs/<slug:slug>/", views.job_detail, name="job_detail"),
    path("jobs/<slug:slug>/apply/", views.job_apply, name="job_apply"),
    path("category/<slug:slug>/", views.category_detail, name="category_detail"),
    path("<slug:category_slug>/<slug:slug>/", views.review_detail, name="review_detail"),
    path("<slug:slug>/", views.static_page, name="static_page"),
]
