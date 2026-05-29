from flask import Flask, render_template, request, redirect, url_for, jsonify, flash
import csv
import io
import requests
import base64
import json
import os
import database
import random
import re
import time

app = Flask(__name__)
app.secret_key = 'hamar_ai_crm_secret_key_ultra_secure_123'

# Ensure database is initialized on startup
database.init_db()

# Helper to format WhatsApp numbers (default to India +91 if 10-digit)
def format_whatsapp_number(mobile):
    if not mobile:
        return ""
    clean_mobile = "".join(filter(str.isdigit, str(mobile)))
    if clean_mobile.startswith('0'):
        clean_mobile = clean_mobile.lstrip('0')
    if len(clean_mobile) == 10:
        clean_mobile = "91" + clean_mobile
    return clean_mobile

# Evolution API Send Message Utility
def send_whatsapp_message(mobile, text, delay_ms=None, presence=None):
    settings = database.get_settings()
    api_url = settings.get('evolution_api_url', '').strip()
    api_key = settings.get('evolution_api_key', '').strip()
    instance = settings.get('evolution_instance_name', 'HamarAI_CRM').strip()
    
    # Standardize mobile format (strip symbols, prefix country code if needed)
    clean_mobile = format_whatsapp_number(mobile)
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
    
    final_delay = delay_ms if delay_ms is not None else int(settings.get('whatsapp_delay', 1200))
    final_presence = presence if presence is not None else "composing"
    
    payload = {
        "number": clean_mobile,
        "text": text,
        "options": {
            "delay": final_delay,
            "presence": final_presence,
            "linkPreview": True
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
        return False, f"Network connection failed: {str(e)}"

# Evolution API Send Media Utility
def send_whatsapp_media(mobile, text, media_base64, mimetype, filename, delay_ms=None, presence=None):
    settings = database.get_settings()
    api_url = settings.get('evolution_api_url', '').strip()
    api_key = settings.get('evolution_api_key', '').strip()
    instance = settings.get('evolution_instance_name', 'HamarAI_CRM').strip()
    
    clean_mobile = format_whatsapp_number(mobile)
    if not clean_mobile:
        return False, "Invalid mobile number"
        
    if not api_url or not api_key:
        print(f"[Evolution API MOCK MEDIA] Sending file {filename} ({mimetype}) to {clean_mobile} with caption: {text}")
        return True, "Mock Sent (Settings not configured)"
        
    endpoint = f"{api_url.rstrip('/')}/message/sendMedia/{instance}"
    
    headers = {
        "apikey": api_key,
        "Content-Type": "application/json"
    }
    
    media_type = "document"
    if mimetype:
        if 'image' in mimetype:
            media_type = "image"
        elif 'video' in mimetype:
            media_type = "video"
        elif 'audio' in mimetype:
            media_type = "audio"
            
    final_delay = delay_ms if delay_ms is not None else int(settings.get('whatsapp_delay', 1200))
    final_presence = presence if presence is not None else "composing"
    
    payload = {
        "number": clean_mobile,
        "mediatype": media_type,
        "mimetype": mimetype,
        "caption": text,
        "media": media_base64,
        "fileName": filename,
        "options": {
            "delay": final_delay,
            "presence": final_presence
        }
    }
    
    try:
        response = requests.post(endpoint, json=payload, headers=headers, timeout=20)
        if response.status_code in [200, 201]:
            return True, "Message and media sent successfully"
        else:
            print(f"[Evolution API Media Error] Code {response.status_code}: {response.text}")
            return False, f"API Error ({response.status_code}): {response.text}"
    except Exception as e:
        print(f"[Evolution API Media Exception] {str(e)}")
        return False, f"Network connection failed: {str(e)}"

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
    mobile = format_whatsapp_number(request.form.get('mobile'))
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
    mobile = format_whatsapp_number(request.form.get('mobile'))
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
                # Strip extra characters and format phone numbers
                clean_mobile = format_whatsapp_number(mobile)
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
    return redirect(url_for('dashboard'))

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
    mobile = format_whatsapp_number(request.form.get('mobile'))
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
    mobile = format_whatsapp_number(request.form.get('mobile'))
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
                clean_mobile = format_whatsapp_number(mobile)
                database.add_lead(name=name, mobile=clean_mobile, category=category)
                imported_count += 1
                
        flash(f'Successfully imported {imported_count} prospective leads into category "{category}"!', 'success')
    except Exception as e:
        flash(f'Error parsing CSV file: {str(e)}', 'danger')
        
    return redirect(url_for('marketing'))

@app.route('/marketing/delete-bulk', methods=['POST'])
def delete_marketing_leads_bulk():
    data = request.get_json() or {}
    lead_ids = data.get('lead_ids', [])
    
    if not lead_ids:
        return jsonify({'success': False, 'message': 'No leads selected.'})
        
    try:
        database.delete_leads_bulk(lead_ids)
        return jsonify({'success': True, 'message': f'Successfully deleted {len(lead_ids)} prospective leads!'})
    except Exception as e:
        return jsonify({'success': False, 'message': f'Error executing bulk deletion: {str(e)}'})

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

@app.route('/campaigns')
def campaigns():
    category_filter = request.args.get('category', 'All')
    search_filter = request.args.get('search', '')
    
    # Fetch leads using category and search filters
    leads_list = database.get_leads(category=category_filter, search=search_filter)
    categories = database.get_lead_categories()
    templates = database.get_templates()
    
    return render_template('campaigns.html',
                           leads=leads_list,
                           categories=categories,
                           templates=templates,
                           selected_category=category_filter,
                           search_query=search_filter,
                           active_page='campaigns')

# Helper to parse SpinTax patterns like {Hello|Hi|Hey}
def parse_spintax(text):
    if not text:
        return ""
    pattern = re.compile(r'\{([^{}]+)\}')
    while True:
        match = pattern.search(text)
        if not match:
            break
        options = match.group(1).split('|')
        text = text.replace(match.group(0), random.choice(options), 1)
    return text

@app.route('/campaigns/send-whatsapp', methods=['POST'])
def send_campaign_whatsapp():
    lead_ids_raw = request.form.get('lead_ids', '[]')
    message_text = request.form.get('message', '').strip()
    
    # Retrieve Anti-Ban Shield settings
    antiban_spintax = request.form.get('antiban_spintax') == 'true'
    antiban_typing = request.form.get('antiban_typing') == 'true'
    antiban_batching = request.form.get('antiban_batching') == 'true'
    
    try:
        delay_min = int(request.form.get('antiban_delay_min', 5))
        delay_max = int(request.form.get('antiban_delay_max', 12))
    except ValueError:
        delay_min = 5
        delay_max = 12
        
    try:
        lead_ids = json.loads(lead_ids_raw)
    except Exception:
        return jsonify({'success': False, 'message': 'Invalid lead list format.'})
        
    if not lead_ids or not message_text:
        return jsonify({'success': False, 'message': 'No leads selected or empty message.'})
        
    # Handle media file upload
    media_file = request.files.get('media_file')
    media_base64 = None
    mimetype = None
    filename = None
    
    if media_file and media_file.filename:
        try:
            mimetype = media_file.mimetype
            filename = media_file.filename
            file_content = media_file.read()
            media_base64 = base64.b64encode(file_content).decode('utf-8')
        except Exception as e:
            return jsonify({'success': False, 'message': f'Error reading media file: {str(e)}'})
            
    success_count = 0
    errors = []
    
    for index, l_id in enumerate(lead_ids):
        # 1. Smart Campaign Batching Pause: pause 35-45 seconds after every 15 messages
        if antiban_batching and index > 0 and index % 15 == 0:
            batch_sleep = random.randint(35, 45)
            print(f"[Anti-Ban Smart Batching] Pausing campaign for {batch_sleep}s after batch of 15...")
            time.sleep(batch_sleep)
            
        # 2. Smart Spacing Delay: pause between message dispatches
        if index > 0:
            msg_sleep = random.randint(delay_min, delay_max)
            print(f"[Anti-Ban Spacing Delay] Pausing for {msg_sleep}s before next message...")
            time.sleep(msg_sleep)
            
        lead = database.get_lead(l_id)
        if not lead:
            continue
            
        personalized_text = message_text.replace('{name}', lead['name'])
        personalized_text = personalized_text.replace('{category}', lead['category'])
        
        # 3. SpinTax parsing
        if antiban_spintax:
            personalized_text = parse_spintax(personalized_text)
            
        # 5. Typing status delays
        delay_ms = random.randint(1500, 3500) if antiban_typing else 100
        presence = "composing" if antiban_typing else "available"
        
        if media_base64:
            ok, error_msg = send_whatsapp_media(lead['mobile'], personalized_text, media_base64, mimetype, filename, delay_ms=delay_ms, presence=presence)
        else:
            ok, error_msg = send_whatsapp_message(lead['mobile'], personalized_text, delay_ms=delay_ms, presence=presence)
            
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

@app.route('/api/analytics')
def api_analytics():
    summary = database.get_analytics_summary()
    return jsonify(summary)

if __name__ == '__main__':
    # Determine port
    port = int(os.environ.get('PORT', 5000))
    print(f"Hamar AI CRM running on http://127.0.0.1:{port}")
    app.run(host='0.0.0.0', port=port, debug=True)
