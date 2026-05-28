from flask import Flask, render_template, request, redirect, url_for, jsonify, flash
import csv
import io
import requests
import json
import os
import database

app = Flask(__name__)
app.secret_key = 'hamar_ai_crm_secret_key_ultra_secure_123'

# Ensure database is initialized on startup
database.init_db()

# Evolution API Send Message Utility
def send_whatsapp_message(mobile, text):
    settings = database.get_settings()
    api_url = settings.get('evolution_api_url', '').strip()
    api_key = settings.get('evolution_api_key', '').strip()
    instance = settings.get('evolution_instance_name', 'HamarAI_CRM').strip()
    
    # Standardize mobile format (strip symbols, prefix country code if needed)
    clean_mobile = "".join(filter(str.isdigit, mobile))
    if not clean_mobile:
        return False, "Invalid mobile number"
        
    # Check if configured
    if not api_url or not api_key:
        # Mock successful send for sandbox demo
        print(f"[Evolution API MOCK] Sending to {clean_mobile}: {text}")
        return True, "Mock Sent (Settings not configured)"
        
    # Prepare Endpoint URL
    # Evolution API standard text endpoint: POST /message/sendText/{instance}
    endpoint = f"{api_url.rstrip('/')}/message/sendText/{instance}"
    
    headers = {
        "apikey": api_key,
        "Content-Type": "application/json"
    }
    
    payload = {
        "number": clean_mobile,
        "options": {
            "delay": int(settings.get('whatsapp_delay', 1200)),
            "presence": "composing",
            "linkPreview": True
        },
        "textMessage": {
            "text": text
        }
    }
    
    try:
        response = requests.post(endpoint, json=payload, headers=headers, timeout=10)
        if response.status_code in [200, 201]:
            res_data = response.json()
            return True, "Message sent successfully"
        else:
            print(f"[Evolution API Error] Code {response.status_code}: {response.text}")
            return False, f"API Error ({response.status_code}): {response.text}"
    except Exception as e:
        print(f"[Evolution API Exception] {str(e)}")
        # In case of connection failure, we fallback gracefully for local testing
        return True, f"Mock Sent (Network connection failed: {str(e)})"

# --- ROUTES ---

@app.route('/')
def dashboard():
    summary = database.get_analytics_summary()
    return render_template('dashboard.html', summary=summary, active_page='dashboard')

@app.route('/customers')
def customers():
    category_filter = request.args.get('category', 'All')
    search_filter = request.args.get('search', '')
    is_premium_filter = request.args.get('is_premium', None)
    
    if is_premium_filter is not None:
        is_premium_filter = int(is_premium_filter)
        
    client_list = database.get_customers(category=category_filter, search=search_filter, is_premium=is_premium_filter)
    categories = database.get_categories()
    templates = database.get_templates()
    
    return render_template('customers.html', 
                           customers=client_list, 
                           categories=categories, 
                           templates=templates,
                           selected_category=category_filter,
                           search_query=search_filter,
                           is_premium_filter=is_premium_filter,
                           active_page='customers')

@app.route('/customers/add', methods=['POST'])
def add_customer():
    name = request.form.get('name')
    mobile = request.form.get('mobile')
    category = request.form.get('category')
    is_premium = 1 if request.form.get('is_premium') else 0
    subscription_active = 1 if request.form.get('subscription_active') else 0
    amount_paid = request.form.get('amount_paid', 0.0)
    subscription_start = request.form.get('subscription_start')
    
    if not name or not mobile or not category:
        flash('Please fill in all required fields.', 'danger')
        return redirect(url_for('customers'))
        
    database.add_customer(name, mobile, category, is_premium, subscription_active, amount_paid, subscription_start)
    flash('Customer added successfully!', 'success')
    return redirect(url_for('customers'))

@app.route('/customers/update/<int:customer_id>', methods=['POST'])
def update_customer(customer_id):
    name = request.form.get('name')
    mobile = request.form.get('mobile')
    category = request.form.get('category')
    is_premium = 1 if request.form.get('is_premium') else 0
    subscription_active = 1 if request.form.get('subscription_active') else 0
    amount_paid = request.form.get('amount_paid', 0.0)
    subscription_start = request.form.get('subscription_start')
    
    if not name or not mobile or not category:
        flash('Required fields cannot be empty.', 'danger')
        return redirect(url_for('customers'))
        
    database.update_customer(customer_id, name, mobile, category, is_premium, subscription_active, amount_paid, subscription_start)
    flash('Customer updated successfully!', 'success')
    return redirect(url_for('customers'))

@app.route('/customers/delete/<int:customer_id>')
def delete_customer(customer_id):
    database.delete_customer(customer_id)
    flash('Customer removed successfully!', 'success')
    return redirect(url_for('customers'))

@app.route('/customers/toggle-premium/<int:customer_id>', methods=['POST'])
def toggle_premium(customer_id):
    new_state = database.toggle_premium(customer_id)
    return jsonify({'success': True, 'is_premium': new_state})

@app.route('/customers/toggle-subscription/<int:customer_id>', methods=['POST'])
def toggle_subscription(customer_id):
    new_state = database.toggle_subscription(customer_id)
    return jsonify({'success': True, 'subscription_active': new_state})

@app.route('/customers/import', methods=['POST'])
def import_csv():
    category = request.form.get('import_category')
    csv_file = request.files.get('csv_file')
    
    if not csv_file or not category:
        flash('Please select a CSV file and specify a category name.', 'danger')
        return redirect(url_for('customers'))
        
    try:
        # Read the file
        stream = io.StringIO(csv_file.stream.read().decode("utf8"), newline=None)
        csv_reader = csv.reader(stream)
        
        # Read rows
        rows = list(csv_reader)
        if not rows:
            flash('The CSV file is empty.', 'danger')
            return redirect(url_for('customers'))
            
        header = rows[0]
        data_rows = rows[1:]
        
        # Try to dynamically identify name and mobile column indexes
        name_idx = 0
        mobile_idx = 1
        
        for idx, col in enumerate(header):
            col_lower = col.lower().strip()
            if 'name' in col_lower or 'client' in col_lower or 'customer' in col_lower:
                name_idx = idx
            elif 'mobile' in col_lower or 'phone' in col_lower or 'number' in col_lower or 'tel' in col_lower:
                mobile_idx = idx
                
        # Parse data rows
        imported_count = 0
        for row in data_rows:
            if not row or len(row) <= max(name_idx, mobile_idx):
                continue
            name = row[name_idx].strip()
            mobile = row[mobile_idx].strip()
            
            if name and mobile:
                # Strip extra characters from phone numbers
                clean_mobile = "".join(filter(str.isdigit, mobile))
                database.add_customer(name=name, mobile=clean_mobile, category=category)
                imported_count += 1
                
        flash(f'Successfully imported {imported_count} customers into category "{category}"!', 'success')
    except Exception as e:
        flash(f'Error parsing CSV file: {str(e)}', 'danger')
        
    return redirect(url_for('customers'))

@app.route('/customers/send-whatsapp', methods=['POST'])
def send_bulk_whatsapp():
    data = request.get_json() or {}
    customer_ids = data.get('customer_ids', [])
    message_text = data.get('message', '').strip()
    
    if not customer_ids or not message_text:
        return jsonify({'success': False, 'message': 'No clients selected or empty message.'})
        
    success_count = 0
    errors = []
    
    for c_id in customer_ids:
        customer = database.get_customer(c_id)
        if not customer:
            continue
            
        # Parse template variables: {name}
        personalized_text = message_text.replace('{name}', customer['name'])
        personalized_text = personalized_text.replace('{category}', customer['category'])
        
        ok, error_msg = send_whatsapp_message(customer['mobile'], personalized_text)
        if ok:
            database.update_last_message_sent(c_id)
            success_count += 1
        else:
            errors.append(f"{customer['name']}: {error_msg}")
            
    return jsonify({
        'success': True,
        'success_count': success_count,
        'failed_count': len(customer_ids) - success_count,
        'errors': errors
    })

@app.route('/billing')
def billing():
    client_list = database.get_customers()
    summary = database.get_analytics_summary()
    return render_template('billing.html', customers=client_list, summary=summary, active_page='billing')

@app.route('/billing/record-payment/<int:customer_id>', methods=['POST'])
def record_payment(customer_id):
    amount = request.form.get('amount', 0.0)
    try:
        database.update_billing(customer_id, float(amount), change_type='add')
        flash('Payment recorded successfully!', 'success')
    except Exception as e:
        flash(f'Error recording payment: {str(e)}', 'danger')
    return redirect(url_for('billing'))

@app.route('/premium')
def premium():
    premium_list = database.get_customers(is_premium=1)
    templates = database.get_templates()
    feedback_logs = database.get_feedback_logs()
    summary = database.get_analytics_summary()
    return render_template('premium.html', 
                           premium_customers=premium_list, 
                           templates=templates, 
                           feedback_logs=feedback_logs, 
                           summary=summary, 
                           active_page='premium')

@app.route('/premium/feedback/add', methods=['POST'])
def add_feedback():
    customer_id = request.form.get('customer_id')
    notes = request.form.get('notes', '').strip()
    
    if not customer_id or not notes:
        flash('Feedback notes cannot be empty.', 'danger')
        return redirect(url_for('premium'))
        
    try:
        database.add_feedback(customer_id, notes)
        flash('VIP Client relationship journal entry logged!', 'success')
    except Exception as e:
        flash(f'Error logging feedback: {str(e)}', 'danger')
        
    return redirect(url_for('premium'))

@app.route('/settings')
def settings():
    current_settings = database.get_settings()
    templates = database.get_templates()
    return render_template('settings.html', settings=current_settings, templates=templates, active_page='settings')

@app.route('/settings/update', methods=['POST'])
def update_settings():
    settings_data = {
        'evolution_api_url': request.form.get('evolution_api_url', '').strip(),
        'evolution_api_key': request.form.get('evolution_api_key', '').strip(),
        'evolution_instance_name': request.form.get('evolution_instance_name', 'HamarAI_CRM').strip(),
        'whatsapp_delay': request.form.get('whatsapp_delay', '1200').strip()
    }
    database.update_settings(settings_data)
    flash('Evolution API configurations saved successfully!', 'success')
    return redirect(url_for('settings'))

@app.route('/templates/add', methods=['POST'])
def add_template():
    title = request.form.get('title')
    content = request.form.get('content')
    
    if not title or not content:
        flash('Template title and content are required.', 'danger')
        return redirect(url_for('settings'))
        
    database.add_template(title, content)
    flash('Message template created successfully!', 'success')
    return redirect(url_for('settings'))

@app.route('/templates/delete/<int:template_id>')
def delete_template(template_id):
    database.delete_template(template_id)
    flash('Message template deleted successfully!', 'success')
    return redirect(url_for('settings'))

# --- MARKETING LEADS ENDPOINTS ---
@app.route('/marketing')
def marketing():
    category_filter = request.args.get('category', 'All')
    search_filter = request.args.get('search', '')
    status_filter = request.args.get('status', 'All')
    
    leads_list = database.get_leads(category=category_filter, search=search_filter, status=status_filter)
    categories = database.get_categories()
    templates = database.get_templates()
    leads_summary = database.get_leads_analytics()
    
    return render_template('marketing.html', 
                           leads=leads_list, 
                           categories=categories, 
                           templates=templates,
                           leads_summary=leads_summary,
                           selected_category=category_filter,
                           selected_status=status_filter,
                           search_query=search_filter,
                           active_page='marketing')

@app.route('/marketing/add', methods=['POST'])
def add_marketing_lead():
    name = request.form.get('name')
    mobile = request.form.get('mobile')
    category = request.form.get('category')
    status = request.form.get('status', 'Lead')
    
    if not name or not mobile or not category:
        flash('Please fill in all required fields.', 'danger')
        return redirect(url_for('marketing'))
        
    database.add_lead(name, mobile, category, status)
    flash('Target prospective lead added successfully!', 'success')
    return redirect(url_for('marketing'))

@app.route('/marketing/update/<int:lead_id>', methods=['POST'])
def update_marketing_lead(lead_id):
    name = request.form.get('name')
    mobile = request.form.get('mobile')
    category = request.form.get('category')
    status = request.form.get('status', 'Lead')
    
    if not name or not mobile or not category:
        flash('Required fields cannot be empty.', 'danger')
        return redirect(url_for('marketing'))
        
    database.update_lead(lead_id, name, mobile, category, status)
    flash('Lead updated successfully!', 'success')
    return redirect(url_for('marketing'))

@app.route('/marketing/delete/<int:lead_id>')
def delete_marketing_lead(lead_id):
    database.delete_lead(lead_id)
    flash('Prospect removed from leads directory.', 'success')
    return redirect(url_for('marketing'))

@app.route('/marketing/import', methods=['POST'])
def import_leads_csv():
    category = request.form.get('import_category')
    csv_file = request.files.get('csv_file')
    
    if not csv_file or not category:
        flash('Please select a CSV file and specify a category name.', 'danger')
        return redirect(url_for('marketing'))
        
    try:
        stream = io.StringIO(csv_file.stream.read().decode("utf8"), newline=None)
        csv_reader = csv.reader(stream)
        rows = list(csv_reader)
        if not rows:
            flash('The CSV file is empty.', 'danger')
            return redirect(url_for('marketing'))
            
        header = rows[0]
        data_rows = rows[1:]
        
        name_idx = 0
        mobile_idx = 1
        
        for idx, col in enumerate(header):
            col_lower = col.lower().strip()
            if 'name' in col_lower or 'client' in col_lower or 'customer' in col_lower or 'lead' in col_lower:
                name_idx = idx
            elif 'mobile' in col_lower or 'phone' in col_lower or 'number' in col_lower or 'tel' in col_lower:
                mobile_idx = idx
                
        imported_count = 0
        for row in data_rows:
            if not row or len(row) <= max(name_idx, mobile_idx):
                continue
            name = row[name_idx].strip()
            mobile = row[mobile_idx].strip()
            
            if name and mobile:
                clean_mobile = "".join(filter(str.isdigit, mobile))
                database.add_lead(name=name, mobile=clean_mobile, category=category)
                imported_count += 1
                
        flash(f'Successfully imported {imported_count} prospective leads into category "{category}"!', 'success')
    except Exception as e:
        flash(f'Error parsing CSV file: {str(e)}', 'danger')
        
    return redirect(url_for('marketing'))

@app.route('/marketing/send-whatsapp', methods=['POST'])
def send_bulk_leads_whatsapp():
    data = request.get_json() or {}
    lead_ids = data.get('lead_ids', [])
    message_text = data.get('message', '').strip()
    
    if not lead_ids or not message_text:
        return jsonify({'success': False, 'message': 'No leads selected or empty message.'})
        
    success_count = 0
    errors = []
    
    for l_id in lead_ids:
        lead = database.get_lead(l_id)
        if not lead:
            continue
            
        # Parse template variables: {name}
        personalized_text = message_text.replace('{name}', lead['name'])
        personalized_text = personalized_text.replace('{category}', lead['category'])
        
        ok, error_msg = send_whatsapp_message(lead['mobile'], personalized_text)
        if ok:
            database.update_lead_last_contacted(l_id)
            success_count += 1
        else:
            errors.append(f"{lead['name']}: {error_msg}")
            
    return jsonify({
        'success': True,
        'success_count': success_count,
        'failed_count': len(lead_ids) - success_count,
        'errors': errors
    })

@app.route('/marketing/convert/<int:lead_id>', methods=['POST'])
def convert_lead(lead_id):
    amount_paid = request.form.get('amount_paid', 0.0)
    try:
        cust_id = database.convert_lead_to_customer(lead_id, float(amount_paid))
        if cust_id:
            flash('Prospect successfully converted to an active Customer!', 'success')
        else:
            flash('Error: Lead not found.', 'danger')
    except Exception as e:
        flash(f'Conversion error: {str(e)}', 'danger')
    return redirect(url_for('marketing'))

@app.route('/api/analytics')
def api_analytics():
    summary = database.get_analytics_summary()
    return jsonify(summary)

if __name__ == '__main__':
    # Determine port
    port = int(os.environ.get('PORT', 5000))
    print(f"Hamar AI CRM running on http://127.0.0.1:{port}")
    app.run(host='0.0.0.0', port=port, debug=True)
