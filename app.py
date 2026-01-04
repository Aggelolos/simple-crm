from flask import Flask, render_template, request, redirect, url_for, flash, session, jsonify
import sqlite3
import hashlib
from functools import wraps


app = Flask(__name__)
app.secret_key = "secret_key_for_session"

#CONFIG & HELPERS
def get_db_connection():
    db = sqlite3.connect('data.db')
    db.row_factory = sqlite3.Row
    return db

def hash_md5_for_project(username, password):
    combined = username + password
    return hashlib.md5(combined.encode('utf-8')).hexdigest()

def roles_permitted(roles):
    def decorator(f):
        @wraps(f)
        def wrapper(*args, **kwargs):
            if 'userid' not in session:
                return redirect(url_for('login'))
            if session.get('role') not in roles:
                flash("Access denied.")
                return redirect(url_for('login'))
            return f(*args, **kwargs)
        return wrapper
    return decorator

#SETUP DATABASE
def init_db():
    db = get_db_connection()
    # Create Users Table
    db.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL,
            role TEXT NOT NULL,
            active INTERGER DEFAULT 1
        )
    """)
    # Create Customers Table
    db.execute("""
        CREATE TABLE IF NOT EXISTS customers (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            surname TEXT NOT NULL,
            email TEXT,
            phone TEXT,
            notes TEXT,
            created_by INTEGER
        )
    """)
    db.commit()
    db.close()

#ROUTES

@app.route('/')
def home():
    if 'userid' in session:
        return redirect(url_for('customer_list'))
    return redirect(url_for('login'))

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        hashed = hash_md5_for_project(username, password)
        
        db = get_db_connection()
        user = db.execute("SELECT * FROM users WHERE username=?", (username,)).fetchone()
        db.close()

        if user and user['password'] == hashed:
            session['userid'] = user['id']
            session['role'] = user['role']
            return redirect(url_for('customer_list'))
        else:
            flash("Invalid credentials")
    return render_template('login.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        hashed = hash_md5_for_project(username, password)
        
        db = get_db_connection()
        try:
            db.execute("INSERT INTO users (username, password, role) VALUES (?, ?, ?)", 
                       (username, hashed, 'member'))
            db.commit()
            flash("Registered! Please login.")
            return redirect(url_for('login'))
        except:
            flash("Username exists.")
        finally:
            db.close()
    return render_template('register.html')

@app.route('/customers')
@roles_permitted(['admin', 'member'])
def customer_list():
    db = get_db_connection()
    customers = db.execute("SELECT * FROM customers").fetchall()
    db.close()
    return render_template('customers.html', customers=customers)

#CREATE CUSTOMER
@app.route('/add_customer', methods=['GET', 'POST'])
@roles_permitted(['admin', 'member', 'manager'])
def add_customer():
    if request.method == 'POST':
        db = get_db_connection()
        try:
            current_user = session['userid']
            
            
            if request.is_json:
                data = request.get_json() # Get data from JS
                name = data.get('name')
                surname = data.get('surname')
                email = data.get('email')
                phone = data.get('phone')
                notes = data.get('notes')
                
                db.execute("""
                    INSERT INTO customers (name, surname, email, phone, notes, created_by) 
                    VALUES (?, ?, ?, ?, ?, ?)""",
                    (name, surname, email, phone, notes, current_user))
                db.commit()
                
                
                return jsonify({'success': True, 'message': 'Customer added successfully!'})

           
            else:
                db.execute("""
                    INSERT INTO customers (name, surname, email, phone, notes, created_by) 
                    VALUES (?, ?, ?, ?, ?, ?)""",
                    (request.form['name'], request.form['surname'], request.form['email'], 
                     request.form['phone'], request.form['notes'], current_user))
                db.commit()
                flash("Customer added!")
                return redirect(url_for('customer_list'))

        except Exception as e:
            if request.is_json:
                return jsonify({'success': False, 'message': str(e)})
            flash(f"Error: {e}")
            return redirect(url_for('customer_list'))
        finally:
            db.close()

    return render_template('add_customer.html')

#DELETE THE CUSTOMER
@app.route('/delete_customer/<int:id>')
@roles_permitted(['admin', 'member'])
def delete_customer(id):
    db = get_db_connection()
    try:
        db.execute("DELETE FROM customers WHERE id = ?", (id,))
        db.commit()
        flash("Customer deleted successfully.")
    finally:
        db.close()
    return redirect(url_for('customer_list'))

#EDIT CUSTOMER
@app.route('/edit_customer/<int:id>', methods=['GET', 'POST'])
@roles_permitted(['admin', 'member'])
def edit_customer(id):
    db = get_db_connection()
    try:
        if request.method == 'POST':
            # Update the existing record
            db.execute("""
                UPDATE customers 
                SET name = ?, surname = ?, email = ?, phone = ?, notes = ?
                WHERE id = ?
            """, (request.form['name'], request.form['surname'], request.form['email'], 
                  request.form['phone'], request.form['notes'], id))
            db.commit()
            flash("Customer updated successfully!")
            return redirect(url_for('customer_list'))
        
        # GET request: Fetch the customer data to pre-fill the form
        customer = db.execute("SELECT * FROM customers WHERE id = ?", (id,)).fetchone()
        return render_template('edit_customer.html', customer=customer)
        
    finally:
        db.close()
        
#CREATE USERS
@app.route('/users')
@roles_permitted(['admin', 'manager'])
def user_dashboard():
    db = get_db_connection()
    
    # Select only the safe, necessary columns
    users = db.execute("SELECT id, username, role, active FROM users").fetchall()
    
    db.close()
    
    # Render the new 'users.html' template
    return render_template('users.html', users=users)

@app.route('/toggle_active/<int:user_id>')
@roles_permitted(['admin', 'manager'])
def toggle_active(user_id):
    db = get_db_connection()
    try:
        #Get current status
        user = db.execute("SELECT active FROM users WHERE id = ?", (user_id,)).fetchone()
        
        if user:
            #Switch status: If 1, become 0. If 0, become 1.
            new_status = 0 if user['active'] == 1 else 1
            
            # Update database
            db.execute("UPDATE users SET active = ? WHERE id = ?", (new_status, user_id))
            db.commit()
            flash("User status updated.")
            
    except Exception as e:
        flash(f"Error: {e}")
    finally:
        db.close()
        
    return redirect(url_for('user_dashboard'))

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('login'))

@app.route('/delete_user/<int:user_id>')
@roles_permitted(['admin'])
def delete_user(user_id):
    # Safety Check: Prevent self-deletion
    # We get the current users ID from the session
    if user_id == session.get('user_id'):
        flash("You cannot delete your own admin account!")
        return redirect(url_for('user_dashboard'))

    db = get_db_connection()
    try:
        #Perform the deletion
        db.execute("DELETE FROM users WHERE id = ?", (user_id,))
        db.commit()
        flash("User deleted successfully.")
    except Exception as e:
        flash(f"Error deleting user: {e}")
    finally:
        db.close()
        
    return redirect(url_for('user_dashboard'))

# ADD NEW USER (ADMIN/MANAGER ONLY)
@app.route('/add_user', methods=['GET', 'POST'])
@roles_permitted(['admin', 'manager'])
def add_user():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        role = request.form['role']
        
        # Hash the password
        hashed = hash_md5_for_project(username, password)
        
        db = get_db_connection()
        try:
            db.execute("INSERT INTO users (username, password, role, active) VALUES (?, ?, ?, 1)", 
                       (username, hashed, role))
            db.commit()
            flash(f"User '{username}' created successfully!")
            return redirect(url_for('user_dashboard'))
        except sqlite3.IntegrityError:
            flash("Error: Username already exists.")
        except Exception as e:
            flash(f"An error occurred: {e}")
        finally:
            db.close()
            
    return render_template('add_user.html')

#MANAGER DASHBOARD
@app.route('/manager_dashboard')
@roles_permitted(['admin', 'manager'])
def manager_dashboard():
    db = get_db_connection()
    
    # SQL QUERY EXPLANATION:
    # We join 'users' and 'customers' to count how many customers each user added.
    # LEFT JOIN ensures we still see employees even if they have added 0 customers.
    stats = db.execute("""
        SELECT 
            u.username, 
            u.role, 
            u.active,
            COUNT(c.id) as customer_count 
        FROM users u
        LEFT JOIN customers c ON u.id = c.created_by
        GROUP BY u.id
        ORDER BY customer_count DESC
    """).fetchall()
    
    db.close()
    return render_template('manager_dashboard.html', stats=stats)

if __name__ == '__main__':
    init_db()  # Ensures tables exist
    app.run(debug=True)

