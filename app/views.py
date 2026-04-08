from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.models import User
from django.contrib.auth.decorators import login_required
from .models import Expenses, Category
from datetime import datetime
from django.contrib import messages
from django.core.mail import send_mail
import random,json
from django.db.models import Sum
from django.db.models.functions import TruncMonth 

def index(request):
    return render(request, 'index.html')

def register(request):
    if request.method == 'POST':
        username = request.POST.get('username')
        email = request.POST.get('email')
        password = request.POST.get('password')
        confirm_password = request.POST.get('confirm_password')
        
        if password != confirm_password:
            return render(request, 'register.html',{'error': 'Passwords do not match'})
        
        if User.objects.filter(username=username).exists():
            return render(request, 'register.html',{'error': 'Username already exists'})
        
        if User.objects.filter(email=email).exists():
            return render(request, 'register.html',{'error': 'Email already exists'})

        user = User.objects.create_user(username=username, email=email, password=password)
        
        messages.success(request, 'Account created successfully! Please log in.')
        return redirect('login')
    
    return render(request, 'register.html')

def user_login(request):
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        
        user = authenticate(request, username=username, password=password)
        
        if user is not None:
            login(request, user)
            return redirect('profile')
        else:
            return render(request, 'login.html', {'error': 'Invalid username or password'})
    
    return render(request, 'login.html')

def user_logout(request):
    logout(request)
    messages.success(request, 'Logged out successfully!')
    return redirect('index')

@login_required
def profile(request):
    expenses = Expenses.objects.filter(userid=request.user).order_by('-date')[:5]
    total_expenses = Expenses.objects.filter(userid=request.user).count()
    total_amount = Expenses.objects.filter(userid=request.user).aggregate(total=Sum('amount'))['total'] or 0
    
    # Get this month's total
    today = datetime.now().date()
    this_month = Expenses.objects.filter(
        userid=request.user,
        date__year=today.year,
        date__month=today.month
    )
    month_total = this_month.aggregate(total=Sum('amount'))['total'] or 0
    
    # Get all categories and calculate spending by category
    categories = Category.objects.all()
    category_spending = []
    
    for category in categories:
        category_total = Expenses.objects.filter(
            userid=request.user,
            categoryid=category
        ).aggregate(total=Sum('amount'))['total'] or 0
        
        if category_total > 0:  # Only include categories with spending
            category_spending.append({
                'name': category.category_name,
                'amount': float(category_total)
            })
    
    # Handle empty data case
    if not category_spending:
        category_spending = []
    
    context = {
        'recent_expenses': expenses,
        'total_expenses': total_expenses,
        'total_amount': total_amount,
        'month_total': month_total,
        'categories': categories,
        'category_spending': json.dumps(category_spending),
    }
    return render(request, 'profile.html', context)


@login_required
def expense_list(request):
    expenses = Expenses.objects.filter(userid=request.user).order_by('-date')
    categories = Category.objects.all()
    
    category_filter = request.GET.get('category')
    date_filter = request.GET.get('date')
    
    if category_filter:
        expenses = expenses.filter(categoryid__category_name=category_filter)
    
    if date_filter:
        expenses = expenses.filter(date=date_filter)
    
    # Calculate total amount
    total_amount = expenses.aggregate(total=Sum('amount'))['total'] or 0
    
    # Get statistics
    today = datetime.now().date()
    this_month = expenses.filter(date__year=today.year, date__month=today.month)
    month_total = this_month.aggregate(total=Sum('amount'))['total'] or 0
    
    context = {
        'expenses': expenses,
        'categories': categories,
        'selected_category': category_filter,
        'selected_date': date_filter,
        'total_amount': total_amount,
        'month_total': month_total,
        'expense_count': expenses.count(),
    }
    return render(request, 'expense_list.html', context)

@login_required
def add_expense(request):
    categories = Category.objects.all()

    if request.method == 'POST':
        category_id = request.POST.get('category')
        amount = request.POST.get('amount')
        date = request.POST.get('date')
        description = request.POST.get('description')

        category = Category.objects.get(id=category_id)

        Expenses.objects.create(
            userid=request.user,
            categoryid=category,
            amount=amount,
            date=date,
            description=description
        )

        return redirect('expense_list')

    return render(request, 'add_expense.html', {'categories': categories})

@login_required
def edit_expense(request, expense_id):
    expense = get_object_or_404(Expenses, id=expense_id, userid=request.user)
    categories = Category.objects.all()
    
    if request.method == 'POST':
        category_id = request.POST.get('category')
        amount = request.POST.get('amount')
        date = request.POST.get('date')
        description = request.POST.get('description')
        
        if not all([category_id, amount, date, description]):
            return render(request, 'edit_expense.html', {'expense': expense, 'categories': categories}, {'error': 'All fields are required'})
        
        try:
            category = Category.objects.get(id=category_id)
            expense.categoryid = category
            expense.amount = amount
            expense.date = date
            expense.description = description
            expense.save()
            return redirect('expense_list')
        except Category.DoesNotExist:
            return render(request, 'edit_expense.html', {'expense': expense, 'categories': categories}, {'error': 'Invalid category selected'})
        except Exception as e:
            return render(request, 'edit_expense.html', {'expense': expense, 'categories': categories}, {'error': f'Error updating expense: {str(e)}'})
    
    return render(request, 'edit_expense.html', {'expense': expense, 'categories': categories})

@login_required
def delete_expense(request, expense_id):
    expense = get_object_or_404(Expenses, id=expense_id, userid=request.user)
    
    if request.method == 'POST':
        expense.delete()
        messages.success(request, 'Expense deleted successfully!')
        return redirect('expense_list')
    
    return render(request, 'delete_expense.html', {'expense': expense})

@login_required
def filter_expense(request):
    category_filter = request.GET.get('category')
    date_filter = request.GET.get('date')
    
    expenses = Expenses.objects.filter(userid=request.user)
    
    if category_filter:
        expenses = expenses.filter(categoryid__category_name=category_filter)
    
    if date_filter:
        expenses = expenses.filter(date=date_filter)
    
    total_amount = expenses.aggregate(total=Sum('amount'))['total'] or 0
    
    context = {
        'expenses': expenses,
        'categories': Category.objects.all(),
        'total_amount': total_amount,
        'selected_category': category_filter,
        'selected_date': date_filter,
    }
    return render(request, 'filter_expense.html', context)



def send_otp(email):
    otp = random.randint(100000, 999999)
    send_mail(
        'Your OTP for Password Reset',
        f'Your OTP is: {otp}',
        '',
        [email],
        fail_silently=False,
    )
    return otp



def password_reset(request):
    if request.method == 'POST':
        email = request.POST['email']
        try:
            user = User.objects.get(email=email)
            otp = send_otp(email)
            context = {'email': email, 'otp': otp}
            return render(request, 'verify_otp.html', context)
        except User.DoesNotExist:
            return render(request, 'password_reset.html', {'error': 'Email not found'})
    return render(request, 'password_reset.html')


def verify_otp(request):
    if request.method == 'POST':
        email = request.POST['email']
        otp_old = request.POST['otp-old']
        otp_entered = request.POST['otp']

        if otp_old == otp_entered:
            return render(request, 'set_newpassword.html', {'email': email})
        else:
            return render(request, 'verify_otp.html', {'error': 'Invalid OTP'})
    return render(request, 'verify_otp.html')



def set_newpassword(request):
    if request.method == 'POST':
        email = request.POST['email']
        confirm_password = request.POST['confirm_password']
        new_password = request.POST['new_password']
        
        if new_password == confirm_password:
            try:
                user = User.objects.get(email=email)
                user.set_password(new_password)
                user.save()
                messages.success(request, 'Password reset successfully! Please log in with your new password.')
                return redirect('login')
            except User.DoesNotExist:
                return render(request, 'set_newpassword.html', {'error': 'User not found'})
        else:
            return render(request, 'set_newpassword.html', {'error': 'Passwords do not match'})
    return render(request, 'set_newpassword.html')