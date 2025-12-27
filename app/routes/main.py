from flask import Blueprint, render_template, request, flash, redirect, url_for
from flask_login import login_required, current_user
from app import db
from app.models import RestaurantProfile, MenuItem, Review
from sqlalchemy import or_

bp = Blueprint('main', __name__)

@bp.route('/')
@bp.route('/index')
@bp.route('/index')
def index():
    # Lovely Deals: Get items marked as deal
    lovely_deals = MenuItem.query.filter_by(is_deal=True, is_available=True).limit(3).all()
    # Today's pick: Random one
    import random
    all_items = MenuItem.query.filter_by(is_available=True).all()
    todays_pick = random.choice(all_items) if all_items else None
    
    return render_template('index.html', lovely_deals=lovely_deals, todays_pick=todays_pick)

@bp.route('/my_offers')
@login_required
def my_offers():
    # Show all active deals
    offers = MenuItem.query.filter_by(is_deal=True, is_available=True).all()
    
    items = []
    if current_user.role == 'restaurant':
        items = current_user.restaurant_profile.menu_items.all()
        
    return render_template('main/my_offers.html', offers=offers, items=items)

@bp.route('/search')
def search():
    query = request.args.get('q', '')
    # naive search
    restaurants = RestaurantProfile.query.filter(RestaurantProfile.name.ilike(f'%{query}%')).all()
    # Search items too?
    items = MenuItem.query.filter(MenuItem.name.ilike(f'%{query}%')).all()
    
    # Advanced filters could go here
    return render_template('main/search_results.html', restaurants=restaurants, items=items, query=query)

@bp.route('/restaurant/<int:restaurant_id>')
def restaurant_details(restaurant_id):
    restaurant = RestaurantProfile.query.get_or_404(restaurant_id)
    menu_items = restaurant.menu_items.all()
    
    # Categorize items
    menu = {}
    for item in menu_items:
        if item.category not in menu:
            menu[item.category] = []
        menu[item.category].append(item)
        
    reviews = restaurant.reviews.order_by(db.desc('timestamp')).all()
        
    return render_template('main/restaurant_details.html', restaurant=restaurant, menu=menu, reviews=reviews)

@bp.route('/add_review/<int:restaurant_id>', methods=['POST'])
@login_required
def add_review(restaurant_id):
    rating = request.form.get('rating', type=int)
    comment = request.form.get('comment')
    
    if not rating:
        flash('Rating is required')
        return redirect(url_for('main.restaurant_details', restaurant_id=restaurant_id))
        
    review = Review(
        user_id=current_user.id,
        restaurant_id=restaurant_id,
        rating=rating,
        comment=comment
    )
    db.session.add(review)
    db.session.commit()
    flash('Review posted!')
    return redirect(url_for('main.restaurant_details', restaurant_id=restaurant_id))

@bp.route('/add_to_cart/<int:item_id>')
@login_required
def add_to_cart(item_id):
    # Simple session cart: list of item IDs
    from flask import session
    item = MenuItem.query.get_or_404(item_id)
    if not item.is_available:
        flash(f'Sorry, {item.name} is currently out of stock.')
        return redirect(request.referrer or url_for('main.index'))
        
    print(f"Adding item {item_id} to cart")
    cart = session.get('cart', [])
    cart.append(item.id)
    session['cart'] = cart
    session.modified = True
    flash('Item added to cart.')
    return redirect(request.referrer or url_for('main.index'))
    # return redirect(url_for('main.view_cart'))

@bp.route('/cart')
@login_required
def view_cart():
    from flask import session
    cart_ids = session.get('cart', [])
    if not cart_ids:
        return render_template('main/cart.html', items=[], total=0)
    
    items = MenuItem.query.filter(MenuItem.id.in_(cart_ids)).all()
    # Note: This logic flattens duplicates if using IN clause only once. 
    # Better to map IDs to objects preserving counts.
    
    cart_items = []
    total = 0
    for i_id in cart_ids:
        # Find item in the fetched list (inefficient but works for small cart)
        item = next((i for i in items if i.id == i_id), None)
        if item:
            cart_items.append(item)
            total += item.price
            
    return render_template('main/cart.html', items=cart_items, total=total)

@bp.route('/checkout', methods=['POST'])
@login_required
def checkout():
    from flask import session
    import json
    from app.models import Order
    
    cart_ids = session.get('cart', [])
    if not cart_ids:
        flash('Cart is empty')
        return redirect(url_for('main.index'))
        
    # Group by restaurant? Simple version: One order per restaurant involved?
    # Or just fail if multiple restaurants? 
    # Let's assume one restaurant per order for simplicity or just first item's restaurant.
    # Ideally should split orders.
    
    items = MenuItem.query.filter(MenuItem.id.in_(cart_ids)).all()
    if not items:
        session.pop('cart', None)
        return redirect(url_for('main.index'))

    # Group items by restaurant
    orders_by_restaurant = {}
    
    for i_id in cart_ids:
        item = next((i for i in items if i.id == i_id), None)
        if item:
            rid = item.restaurant_id
            if rid not in orders_by_restaurant:
                orders_by_restaurant[rid] = {'items': [], 'total': 0}
            orders_by_restaurant[rid]['items'].append(item.name) # Store snapshot
            orders_by_restaurant[rid]['total'] += item.price
            
    for rid, data in orders_by_restaurant.items():
        order = Order(
            user_id=current_user.id,
            restaurant_id=rid,
            status='Order Received',
            total_price=data['total'],
            items_snapshot=json.dumps(data['items'])
        )
        db.session.add(order)
        
    db.session.commit()
    session.pop('cart', None)
    flash('Order placed successfully!')
    return redirect(url_for('main.my_orders'))

@bp.route('/my_orders')
@login_required
def my_orders():
    # orders = current_user.orders.order_by(db.desc('timestamp')).all()
    # Need to verify if timestamp is in Order model. Yes it is.
    # Also need to make sure db is imported. Yes it is.
    orders = current_user.orders.order_by(db.desc('timestamp')).all()
    return render_template('main/my_orders.html', orders=orders)


@bp.route('/feeling_lucky')
def feeling_lucky():
    import random
    ids = [r.id for r in RestaurantProfile.query.all()]
    if not ids:
        flash('No restaurants found!')
        return redirect(url_for('main.index'))
    random_id = random.choice(ids)
    return redirect(url_for('main.restaurant_details', restaurant_id=random_id))


@bp.route('/complaint', methods=['GET', 'POST'])
@login_required
def complaint():
    if request.method == 'POST':
        from app.models import Complaint
        subject = request.form.get('subject')
        description = request.form.get('description')
        
        if not subject or not description:
            flash('Subject and description are required.')
        else:
            new_complaint = Complaint(
                user_id=current_user.id,
                subject=subject,
                description=description
            )
            db.session.add(new_complaint)
            db.session.commit()
            flash('Your complaint has been submitted. We will review it shortly.')
            return redirect(url_for('main.index'))
            
    return render_template('main/complaint.html')

