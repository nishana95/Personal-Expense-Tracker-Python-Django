from django.urls import path
from .import views
from django.conf import settings
from django.conf.urls.static import static

urlpatterns = [
   
    path('', views.index, name='index'),
    path('register/', views.register, name='register'),
    path('login/', views.user_login, name='login'),
    path('logout/', views.user_logout, name='logout'),
    path('profile/', views.profile, name='profile'),
    path('add/', views.add_expense, name='add_expense'),
    path('list/', views.expense_list, name='expense_list'),
    path('password_reset/', views.password_reset, name='password_reset'),
    path('verify_otp/', views.verify_otp, name='verify_otp'),
    path('set_new_password/', views.set_newpassword, name='set_newpassword'),
    path('edit/<int:expense_id>/', views.edit_expense, name='edit_expense'),
    path('delete/<int:expense_id>/', views.delete_expense, name='delete_expense'),
    path('filter/', views.filter_expense, name='filter_expense'),
]+ static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)


