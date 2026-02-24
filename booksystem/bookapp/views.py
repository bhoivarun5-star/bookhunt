from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login, authenticate, logout
from django.contrib.auth.forms import UserCreationForm, AuthenticationForm
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from .models import Book, BookRequest, Notification, Profile
from math import radians, cos, sin, asin, sqrt

def haversine(lon1, lat1, lon2, lat2):
    """
    Calculate the great circle distance between two points 
    on the earth (specified in decimal degrees)
    """
    # convert decimal degrees to radians 
    lon1, lat1, lon2, lat2 = map(radians, [lon1, lat1, lon2, lat2])

    # haversine formula 
    dlon = lon2 - lon1 
    dlat = lat2 - lat1 
    a = sin(dlat/2)**2 + cos(lat1) * cos(lat2) * sin(dlon/2)**2
    c = 2 * asin(sqrt(a)) 
    r = 6371 # Radius of earth in kilometers. Use 3956 for miles
    return c * r

def signup_view(request):
    if request.method == 'POST':
        form = UserCreationForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            return redirect('home')
    else:
        form = UserCreationForm()
    return render(request, 'signup.html', {'form': form})

def login_view(request):
    if request.method == 'POST':
        form = AuthenticationForm(request, data=request.POST)
        if form.is_valid():
            username = form.cleaned_data.get('username')
            password = form.cleaned_data.get('password')
            user = authenticate(username=username, password=password)
            if user is not None:
                login(request, user)
                return redirect('home')
    else:
        form = AuthenticationForm()
    return render(request, 'login.html', {'form': form})

@login_required
def logout_view(request):
    logout(request)
    return redirect('login')

@login_required
def home_view(request):
    books = Book.objects.filter(is_available=True)
    user_lat = request.GET.get('lat')
    user_lng = request.GET.get('lng')

    if user_lat and user_lng:
        user_lat = float(user_lat)
        user_lng = float(user_lng)
        # Update user profile location
        profile = request.user.profile
        profile.latitude = user_lat
        profile.longitude = user_lng
        profile.save()

        # Calculate distance for each book
        for book in books:
            book.distance = haversine(user_lng, user_lat, book.longitude, book.latitude)
        
        # Sort by distance
        books = sorted(books, key=lambda x: x.distance)
    else:
        # If no query params, check profile
        profile = request.user.profile
        if profile.latitude and profile.longitude:
            for book in books:
                book.distance = haversine(profile.longitude, profile.latitude, book.longitude, book.latitude)
            books = sorted(books, key=lambda x: x.distance)

    return render(request, 'index.html', {'books': books})

@login_required
def upload_book_view(request):
    if request.method == 'POST':
        title = request.POST.get('title')
        description = request.POST.get('description')
        price = request.POST.get('price')
        image = request.FILES.get('image')
        lat = request.POST.get('latitude')
        lng = request.POST.get('longitude')
        
        if title and price and image and lat and lng:
            Book.objects.create(
                owner=request.user,
                title=title,
                description=description,
                price=price,
                image=image,
                latitude=float(lat),
                longitude=float(lng)
            )
            messages.success(request, 'Book uploaded successfully!')
            return redirect('home')
        else:
            messages.error(request, 'Please fill all fields and provide location.')
            
    return render(request, 'upload.html')

@login_required
def send_request_view(request, book_id):
    book = get_object_or_404(Book, id=book_id)
    if book.owner == request.user:
        messages.error(request, "You can't buy your own book!")
        return redirect('home')
    
    existing_request = BookRequest.objects.filter(book=book, buyer=request.user).first()
    if existing_request:
        messages.info(request, "You have already sent a request for this book.")
    else:
        BookRequest.objects.create(book=book, buyer=request.user)
        messages.success(request, "Request sent to the owner.")
    
    return redirect('home')

@login_required
def manage_requests_view(request):
    received_requests = BookRequest.objects.filter(book__owner=request.user, status='pending')
    sent_requests = BookRequest.objects.filter(buyer=request.user)
    return render(request, 'requests.html', {
        'received_requests': received_requests,
        'sent_requests': sent_requests
    })

@login_required
def approve_request_view(request, request_id):
    book_request = get_object_or_404(BookRequest, id=request_id, book__owner=request.user)
    book = book_request.book
    
    # Update request status
    book_request.status = 'accepted'
    book_request.save()
    
    # Mark book as unavailable
    book.is_available = False
    book.save()
    
    # Create notification for the buyer
    Notification.objects.create(
        user=book_request.buyer,
        message=f"Your request for the book '{book.title}' has been approved by {request.user.username}!"
    )
    
    # Reject other requests for the same book
    BookRequest.objects.filter(book=book, status='pending').update(status='rejected')
    
    messages.success(request, "Request approved. The book has been removed from listings.")
    return redirect('manage_requests')

@login_required
def notifications_view(request):
    notifications = request.user.notifications.all().order_by('-created_at')
    # Mark as read
    notifications.update(is_read=True)
    return render(request, 'notifications.html', {'notifications': notifications})
