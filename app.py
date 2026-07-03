from flask import Flask, render_template, request, redirect, url_for, flash
from flask_sqlalchemy import SQLAlchemy
from datetime import datetime, timedelta

app = Flask(__name__)
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///poultry_farm.db'
app.config['SECRET_KEY'] = 'supersecretpoultrykey'
db = SQLAlchemy(app)

# Database Model to track daily production per compartment
class EggLog(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    set_number = db.Column(db.Integer, nullable=False)      # 1, 2, 3, 4 (for the 3.5 sets)
    side = db.Column(db.String(10), nullable=False)         # 'Left' or 'Right'
    compartment = db.Column(db.Integer, nullable=False)    # Specific compartment number
    eggs_collected = db.Column(db.Integer, nullable=False) # Number of eggs laid that day
    date = db.Column(db.Date, default=datetime.utcnow)

# Automatically build the database file
with app.app_context():
    db.create_all()

@app.route('/')
def index():
    # Fetch logs from the last 5 days to calculate performance averages
    five_days_ago = datetime.utcnow().date() - timedelta(days=5)
    recent_logs = EggLog.query.filter(EggLog.date >= five_days_ago).all()

    # Aggregate logs by specific compartment
    compartment_data = {}
    for log in recent_logs:
        key = (log.set_number, log.side, log.compartment)
        if key not in compartment_data:
            compartment_data[key] = {'total_eggs': 0, 'entries': 0}
        compartment_data[key]['total_eggs'] += log.eggs_collected
        compartment_data[key]['entries'] += 1

    # Identify underperforming compartments (Average < 1.5 eggs/day for 3-4 birds)
    critical_alerts = []
    for key, stats in compartment_data.items():
        avg_eggs = stats['total_eggs'] / stats['entries']
        if avg_eggs < 1.5:  
            critical_alerts.append({
                'set_number': key[0],
                'side': key[1],
                'compartment': key[2],
                'avg': round(avg_eggs, 2)
            })

    # Get the latest 10 logs to display history
    recent_history = EggLog.query.order_by(EggLog.date.desc(), EggLog.id.desc()).limit(10).all()

    return render_template('index.html', alerts=critical_alerts, history=recent_history)

@app.route('/log', methods=['POST'])
def log_eggs():
    try:
        set_number = int(request.form['set_number'])
        side = request.form['side']
        compartment = int(request.form['compartment'])
        eggs = int(request.form['eggs'])

        # Input bounds check
        if eggs < 0 or eggs > 4:
            return "Error: A single compartment with 3-4 hens cannot lay more than 4 eggs.", 400

        new_log = EggLog(
            set_number=set_number,
            side=side,
            compartment=compartment,
            eggs_collected=eggs
        )
        db.session.add(new_log)
        db.session.commit()
    except Exception as e:
        print(f"Error saving entry: {e}")

    return redirect(url_for('index'))

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)





































