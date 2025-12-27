from flask import Blueprint, render_template, redirect, url_for, flash, request, abort
from flask_login import login_required, current_user
from app import db
from app.models import RestaurantProfile, MenuItem

bp = Blueprint('restaurant', __name__)

@bp.route('/dashboard')
@login_required
def dashboard():
    if current_user.role != 'restaurant':
        flash('Access denied.')
        return redirect(url_for('main.index'))
    
    profile = current_user.restaurant_profile
    if not profile:
        # Should not happen if registered correctly, but handle it
        flash('Restaurant profile not found.')
        return redirect(url_for('main.index'))
        
    menu_items = profile.menu_items.all()
    orders = profile.orders.order_by(db.desc('timestamp')).all()
    
    return render_template('restaurant/dashboard.html', menu_items=menu_items, restaurant=profile, orders=orders)

@bp.route('/add_item', methods=['GET', 'POST'])
@login_required
def add_item():
    if current_user.role != 'restaurant':
        return redirect(url_for('main.index'))
        
    if request.method == 'POST':
        name = request.form['name']
        description = request.form['description']
        price = float(request.form['price'])
        category = request.form['category']
        calories = request.form.get('calories', type=int)
        protein = request.form.get('protein', type=float)
        allergens = request.form.get('allergens')
        
        item = MenuItem(
            restaurant_id=current_user.restaurant_profile.id,
            name=name,
            description=description,
            price=price,
            category=category,
            calories=calories,
            protein=protein,
            allergens=allergens
        )
        db.session.add(item)
        db.session.commit()
        flash('Menu item added!')
        return redirect(url_for('restaurant.dashboard'))
    return render_template('restaurant/add_item.html')

@bp.route('/toggle_availability/<int:item_id>')
@login_required
def toggle_availability(item_id):
    if current_user.role != 'restaurant':
        return redirect(url_for('main.index'))
        
    item = MenuItem.query.get_or_404(item_id)
    if item.restaurant_id != current_user.restaurant_profile.id:
        abort(403)
        
    item.is_available = not item.is_available
    db.session.commit()
    return redirect(url_for('restaurant.dashboard'))

@bp.route('/update_deal/<int:item_id>', methods=['POST'])
@login_required
def update_deal(item_id):
    if current_user.role != 'restaurant':
        return redirect(url_for('main.index'))
        
    item = MenuItem.query.get_or_404(item_id)
    if item.restaurant_id != current_user.restaurant_profile.id:
        abort(403)
        
    action = request.form.get('action')
    
    if action == 'toggle':
        # Simple toggle from dashboard
        item.is_deal = not item.is_deal
        if item.is_deal and item.discount_percentage == 0:
            item.discount_percentage = 10 # Default to 10% if not set
            item.deal_description = "10% Off"
    
    elif action == 'update':
        # Detailed update from My Offers
        is_deal = request.form.get('is_deal') == 'on'
        discount = request.form.get('discount', type=int)
        
        item.is_deal = is_deal
        if discount is not None:
            item.discount_percentage = discount
            item.deal_description = f"{discount}% Off"
            
    db.session.commit()
    return redirect(request.referrer or url_for('restaurant.dashboard'))

@bp.route('/delete_item/<int:item_id>')
@login_required
def delete_item(item_id):
    if current_user.role != 'restaurant':
        return redirect(url_for('main.index'))
        
    item = MenuItem.query.get_or_404(item_id)
    if item.restaurant_id != current_user.restaurant_profile.id:
        abort(403)
        
    db.session.delete(item)
    db.session.commit()
    flash('Item deleted.')
    return redirect(url_for('restaurant.dashboard'))

@bp.route('/update_status', methods=['POST'])
@login_required
def update_status():
    if current_user.role != 'restaurant':
        return redirect(url_for('main.index'))
        
    status = request.form.get('status')
    if status in ['Quiet', 'Busy', 'Peak']:
        current_user.restaurant_profile.rush_hour_status = status
        db.session.commit()
        flash('Status updated.')
    
    
    return redirect(url_for('restaurant.dashboard'))

@bp.route('/update_order_status/<int:order_id>', methods=['POST'])
@login_required
def update_order_status(order_id):
    from app.models import Order
    if current_user.role != 'restaurant':
        return redirect(url_for('main.index'))
        
    order = Order.query.get_or_404(order_id)
    if order.restaurant_id != current_user.restaurant_profile.id:
        abort(403)
        
    status = request.form.get('status')
    if status:
        order.status = status
        db.session.commit()
        flash(f'Order #{order.id} status updated to {status}')
        
    return redirect(url_for('restaurant.dashboard'))
