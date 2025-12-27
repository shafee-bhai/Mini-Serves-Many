from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_required, current_user
from app.models import User, RestaurantProfile
from app import db

bp = Blueprint('admin', __name__)

@bp.route('/dashboard')
@login_required # Add admin check
def dashboard():
    if current_user.role != 'admin':
        flash('Access denied.')
        return redirect(url_for('main.index'))
    
    users = User.query.all()
    restaurants = RestaurantProfile.query.all()
    
    # Check if Complaint model exists (it might not be imported)
    from app.models import Complaint
    complaints = Complaint.query.order_by(Complaint.status.asc(), Complaint.timestamp.desc()).all()
    
    return render_template('admin/dashboard.html', users=users, restaurants=restaurants, complaints=complaints)

@bp.route('/resolve_complaint/<int:complaint_id>', methods=['POST'])
@login_required
def resolve_complaint(complaint_id):
    if current_user.role != 'admin':
        return redirect(url_for('main.index'))
        
    from app.models import Complaint
    complaint = Complaint.query.get_or_404(complaint_id)
    notes = request.form.get('notes')
    
    complaint.status = 'Resolved'
    complaint.resolution_notes = notes
    db.session.commit()
    flash('Complaint marked as resolved.')
    return redirect(url_for('admin.dashboard'))
