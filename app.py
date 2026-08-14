from flask import Flask, render_template, request, jsonify, redirect, url_for, session
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
app.secret_key = 'carbon_secret_key_123'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///database.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db = SQLAlchemy(app)

# Database Models
class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    password = db.Column(db.String(200), nullable=False)
    logs = db.relationship('CarbonLog', backref='user', lazy=True)

class CarbonLog(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    electricity_kwh = db.Column(db.Float, default=0)
    travel_km = db.Column(db.Float, default=0)
    fuel_type = db.Column(db.String(20), default='petrol')
    diet_type = db.Column(db.String(20), default='veg')
    lpg_cylinders = db.Column(db.Float, default=0)
    total_carbon_kg = db.Column(db.Float, nullable=False)
    ai_suggestion = db.Column(db.Text, nullable=True)

with app.app_context():
    db.create_all()

# --- Auth Routes ---
@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        
        if User.query.filter_by(username=username).first():
            return render_template('register.html', error="Username already exists!")
        
        hashed_pw = generate_password_hash(password, method='scrypt')
        new_user = User(username=username, password=hashed_pw)
        db.session.add(new_user)
        db.session.commit()
        return redirect(url_for('login'))
    return render_template('register.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        user = User.query.filter_by(username=username).first()
        
        if user and check_password_hash(user.password, password):
            session['user_id'] = user.id
            session['username'] = user.username
            return redirect(url_for('dashboard'))
        return render_template('login.html', error="Invalid Username or Password!")
    return render_template('login.html')

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('login'))

# --- Main App Routes ---
@app.route('/')
def dashboard():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    return render_template('index.html', username=session['username'])

@app.route('/calculate', methods=['POST'])
def calculate():
    if 'user_id' not in session:
        return jsonify({'error': 'Unauthorized'}), 401
    
    data = request.json
    elec = float(data.get('electricity', 0))
    travel = float(data.get('travel', 0))
    fuel = data.get('fuel', 'petrol')
    diet = data.get('diet', 'veg')
    lpg = float(data.get('lpg', 0))

    # Emission Calculations
    elec_emission = elec * 0.85
    lpg_emission = lpg * 42.5
    
    fuel_factors = {'petrol': 0.12, 'diesel': 0.14, 'electric': 0.03}
    travel_emission = travel * fuel_factors.get(fuel, 0.12)
    
    diet_factors = {'vegan': 60, 'veg': 120, 'nonveg': 210}
    diet_emission = diet_factors.get(diet, 120)

    total_carbon = round(elec_emission + travel_emission + lpg_emission + diet_emission, 2)

    # Dynamic AI Suggestion Logic
    ai_suggestion = generate_ai_suggestions(elec, travel, fuel, diet, total_carbon)

    # Save Log
    new_log = CarbonLog(
        user_id=session['user_id'],
        electricity_kwh=elec,
        travel_km=travel,
        fuel_type=fuel,
        diet_type=diet,
        lpg_cylinders=lpg,
        total_carbon_kg=total_carbon,
        ai_suggestion=ai_suggestion
    )
    db.session.add(new_log)
    db.session.commit()

    return jsonify({
        'total_carbon': total_carbon,
        'breakdown': {
            'electricity': round(elec_emission, 2),
            'travel': round(travel_emission, 2),
            'lpg': round(lpg_emission, 2),
            'diet': round(diet_emission, 2)
        },
        'ai_suggestion': ai_suggestion
    })

def generate_ai_suggestions(elec, travel, fuel, diet, total):
    tips = []
    
    if elec > 120:
        tips.append("🌱 Electricity: Switch to LED bulbs & 5-star energy efficient appliances.")
    if travel > 100:
        if fuel in ['petrol', 'diesel']:
            tips.append("🚲 Transit: Try carpooling or public transport twice a week to lower emissions.")
        elif fuel == 'electric':
            tips.append("⚡ EV Charge: Try charging during off-peak hours using green energy sources.")
    if diet == 'nonveg':
        tips.append("🥗 Diet: Introduce 'Meatless Mondays' to reduce food-based carbon footprint.")
    
    if not tips:
        tips.append("🌟 Great work! Your carbon footprint is below average. Keep maintaining clean habits!")
        
    return "\n\n".join(tips)

if __name__ == '__main__':
    app.run(debug=True)