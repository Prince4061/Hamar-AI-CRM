// --- GLOBAL MODAL FUNCTIONS ---
window.openModal = function(modalId) {
    const modal = document.getElementById(modalId);
    if (modal) {
        modal.classList.add('active');
    }
};

window.closeModal = function(modalId) {
    const modal = document.getElementById(modalId);
    if (modal) {
        modal.classList.remove('active');
    }
};

document.addEventListener('DOMContentLoaded', () => {
    
    // --- MODAL TRIGGERS ---
    const modals = document.querySelectorAll('.modal-overlay');
    const closeButtons = document.querySelectorAll('.modal-close, .btn-close-modal');
    
    closeButtons.forEach(btn => {
        btn.addEventListener('click', (e) => {
            const modal = e.target.closest('.modal-overlay');
            if (modal) {
                modal.classList.remove('active');
            }
        });
    });
    
    modals.forEach(modal => {
        modal.addEventListener('click', (e) => {
            if (e.target === modal) {
                modal.classList.remove('active');
            }
        });
    });

    // --- CSV DRAG & DROP ZONE ---
    const dropzone = document.querySelector('.csv-upload-zone');
    const fileInput = document.getElementById('csvFileInput');
    
    if (dropzone && fileInput) {
        dropzone.addEventListener('click', () => fileInput.click());
        
        dropzone.addEventListener('dragover', (e) => {
            e.preventDefault();
            dropzone.style.borderColor = 'var(--color-primary)';
            dropzone.style.background = 'rgba(139, 92, 246, 0.05)';
        });
        
        ['dragleave', 'drop'].forEach(eventName => {
            dropzone.addEventListener(eventName, (e) => {
                e.preventDefault();
                dropzone.style.borderColor = 'var(--card-border)';
                dropzone.style.background = 'rgba(255, 255, 255, 0.01)';
            });
        });
        
        fileInput.addEventListener('change', (e) => {
            if (fileInput.files.length > 0) {
                const fileName = fileInput.files[0].name;
                dropzone.querySelector('.csv-upload-text').innerHTML = `Selected file: <span>${fileName}</span>`;
            }
        });
        
        dropzone.addEventListener('drop', (e) => {
            if (e.dataTransfer.files.length > 0) {
                fileInput.files = e.dataTransfer.files;
                const fileName = fileInput.files[0].name;
                dropzone.querySelector('.csv-upload-text').innerHTML = `Dropped file: <span>${fileName}</span>`;
            }
        });
    }

    // --- AJAX STATE TOGGLERS (PREMIUM & ACTIVE SWITCHES) ---
    const premiumSwitches = document.querySelectorAll('.premium-toggle');
    const subscriptionSwitches = document.querySelectorAll('.subscription-toggle');
    
    premiumSwitches.forEach(toggle => {
        toggle.addEventListener('change', async (e) => {
            const customerId = e.target.dataset.id;
            try {
                const response = await fetch(`/customers/toggle-premium/${customerId}`, {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' }
                });
                const result = await response.json();
                
                if (result.success) {
                    // Instantly update UI Badge without wiping out the switch
                    const row = e.target.closest('tr');
                    const badgeTextSpan = row ? row.querySelector('.premium-badge-text') : null;
                    
                    if (badgeTextSpan) {
                        if (result.is_premium) {
                            badgeTextSpan.innerHTML = '<span class="badge badge-premium">VIP Premium</span>';
                            window.showNotification('Account upgraded to VIP Premium!', 'warning');
                        } else {
                            badgeTextSpan.innerHTML = '<span class="badge badge-standard">Standard</span>';
                            window.showNotification('Account adjusted to Standard client.', 'success');
                        }
                    }
                }
            } catch (err) {
                console.error("Error toggling premium state: ", err);
                window.showNotification('Failed to update premium status.', 'danger');
                e.target.checked = !e.target.checked; // Revert switch UI on error
            }
        });
    });
    
    subscriptionSwitches.forEach(toggle => {
        toggle.addEventListener('change', async (e) => {
            const customerId = e.target.dataset.id;
            try {
                const response = await fetch(`/customers/toggle-subscription/${customerId}`, {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' }
                });
                const result = await response.json();
                
                if (result.success) {
                    // Update dynamic badge text and show notification
                    const row = e.target.closest('tr');
                    const badgeTextSpan = row ? row.querySelector('.subscription-badge-text') : null;
                    
                    if (badgeTextSpan) {
                        if (result.subscription_active) {
                            badgeTextSpan.innerHTML = '<span class="badge badge-category" style="background: rgba(16,185,129,0.1); color: var(--color-success); border-color: rgba(16,185,129,0.2);">Active</span>';
                            window.showNotification('AI Agent subscription is now Active.', 'success');
                        } else {
                            badgeTextSpan.innerHTML = '<span class="badge badge-standard" style="background: rgba(244,63,94,0.1); color: var(--color-danger); border-color: rgba(244,63,94,0.2);">Suspended</span>';
                            window.showNotification('AI Agent subscription has been Suspended.', 'danger');
                        }
                    }
                }
            } catch (err) {
                console.error("Error toggling subscription: ", err);
                window.showNotification('Failed to update subscription.', 'danger');
                e.target.checked = !e.target.checked; // Revert
            }
        });
    });

    // --- CHECKBOX SELECTIVE SYSTEM (BULK MESSAGING) ---
    const selectAllCheckbox = document.getElementById('selectAll');
    const rowCheckboxes = document.querySelectorAll('.row-checkbox');
    const actionBanner = document.getElementById('actionBanner');
    const selectedCountSpan = document.getElementById('selectedCount');
    
    let selectedIds = [];
    
    function updateSelectionState() {
        selectedIds = [];
        rowCheckboxes.forEach(cb => {
            if (cb.checked) {
                selectedIds.push(cb.value);
            }
        });
        
        if (selectedIds.length > 0) {
            selectedCountSpan.textContent = selectedIds.length;
            actionBanner.classList.add('active');
        } else {
            actionBanner.classList.remove('active');
        }
    }
    
    if (selectAllCheckbox) {
        selectAllCheckbox.addEventListener('change', () => {
            rowCheckboxes.forEach(cb => {
                cb.checked = selectAllCheckbox.checked;
            });
            updateSelectionState();
        });
    }
    
    rowCheckboxes.forEach(cb => {
        cb.addEventListener('change', () => {
            updateSelectionState();
            // If any row checkbox is unchecked, uncheck select all
            if (!cb.checked && selectAllCheckbox) {
                selectAllCheckbox.checked = false;
            }
        });
    });

    // --- BULK WHATSAPP DISPATCH HANDLERS ---
    const openMessageModalBtn = document.getElementById('openMessageModal');
    const messageTemplateSelect = document.getElementById('messageTemplate');
    const whatsappMessageTextarea = document.getElementById('whatsappMessage');
    const submitMessageBtn = document.getElementById('sendBulkMessage');
    
    if (openMessageModalBtn) {
        openMessageModalBtn.addEventListener('click', () => {
            if (selectedIds.length === 0) {
                window.showNotification('No clients selected for messaging.', 'warning');
                return;
            }
            window.openModal('whatsappModal');
        });
    }
    
    if (messageTemplateSelect && whatsappMessageTextarea) {
        messageTemplateSelect.addEventListener('change', () => {
            const selectedOption = messageTemplateSelect.options[messageTemplateSelect.selectedIndex];
            const content = selectedOption.dataset.content || '';
            whatsappMessageTextarea.value = content;
        });
    }
    
    if (submitMessageBtn) {
        submitMessageBtn.addEventListener('click', async () => {
            const message = whatsappMessageTextarea.value.strip ? whatsappMessageTextarea.value.strip() : whatsappMessageTextarea.value;
            if (!message) {
                window.showNotification('Message content cannot be empty.', 'warning');
                return;
            }
            
            // Set Loading state
            const originalText = submitMessageBtn.textContent;
            submitMessageBtn.disabled = true;
            submitMessageBtn.textContent = 'Sending...';
            
            try {
                const response = await fetch('/customers/send-whatsapp', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({
                        customer_ids: selectedIds,
                        message: message
                    })
                });
                
                const result = await response.json();
                
                if (result.success) {
                    if (result.failed_count > 0) {
                        const errorDetails = result.errors.length > 0 ? result.errors.join(', ') : 'Unknown connection issue.';
                        window.showNotification(`Broadcast Completed with failures! Sent: ${result.success_count}, Failed: ${result.failed_count}. Error: ${errorDetails}`, 'danger');
                    } else {
                        window.showNotification(`Broadcast completed! Sent: ${result.success_count}, Failed: ${result.failed_count}`, 'success');
                        
                        // Close modal and reset selection
                        window.closeModal('whatsappModal');
                        whatsappMessageTextarea.value = '';
                        if (messageTemplateSelect) messageTemplateSelect.selectedIndex = 0;
                        
                        rowCheckboxes.forEach(cb => cb.checked = false);
                        if (selectAllCheckbox) selectAllCheckbox.checked = false;
                        updateSelectionState();
                        
                        // Wait a bit and refresh page to show updated "Last message sent" timestamps
                        setTimeout(() => location.reload(), 1500);
                    }
                } else {
                    window.showNotification(result.message || 'Error executing broadcast.', 'danger');
                }
            } catch (err) {
                console.error("Error dispatching broadcast: ", err);
                window.showNotification('Connection failure during WhatsApp dispatch.', 'danger');
            } finally {
                submitMessageBtn.disabled = false;
                submitMessageBtn.textContent = originalText;
            }
        });
    }

    // --- QUICK CLIENT FEEDBACK JOURNAL LOGS ---
    const recordFeedbackBtns = document.querySelectorAll('.btn-record-feedback');
    const feedbackModalInputId = document.getElementById('feedbackCustomerId');
    const feedbackModalClientName = document.getElementById('feedbackClientName');
    
    recordFeedbackBtns.forEach(btn => {
        btn.addEventListener('click', () => {
            const cId = btn.dataset.id;
            const name = btn.dataset.name;
            if (feedbackModalInputId && feedbackModalClientName) {
                feedbackModalInputId.value = cId;
                feedbackModalClientName.textContent = name;
                window.openModal('feedbackModal');
            }
        });
    });

    // --- CHART.JS NEON DATA DASHBOARD VISUALIZATIONS ---
    const revenueCtx = document.getElementById('revenueChart');
    const categoryCtx = document.getElementById('categoryChart');
    const ratioCtx = document.getElementById('ratioChart');
    
    if (revenueCtx || categoryCtx || ratioCtx) {
        // Fetch analytics details dynamically
        fetch('/api/analytics')
            .then(res => res.json())
            .then(data => {
                
                // 1. Revenue monthly growth trend chart
                if (revenueCtx) {
                    const months = data.revenue_history.map(h => h.month);
                    const revenues = data.revenue_history.map(h => h.revenue);
                    
                    const gradient = revenueCtx.getContext('2d').createLinearGradient(0, 0, 0, 300);
                    gradient.addColorStop(0, 'rgba(139, 92, 246, 0.4)');
                    gradient.addColorStop(1, 'rgba(139, 92, 246, 0)');
                    
                    new Chart(revenueCtx.getContext('2d'), {
                        type: 'line',
                        data: {
                            labels: months,
                            datasets: [{
                                label: 'Aggregate Revenue (INR)',
                                data: revenues,
                                borderColor: '#8b5cf6',
                                borderWidth: 3,
                                backgroundColor: gradient,
                                fill: true,
                                tension: 0.4,
                                pointBackgroundColor: '#8b5cf6',
                                pointBorderColor: 'rgba(255, 255, 255, 0.8)',
                                pointHoverRadius: 7
                            }]
                        },
                        options: {
                            responsive: true,
                            maintainAspectRatio: false,
                            plugins: {
                                legend: { display: false }
                            },
                            scales: {
                                y: {
                                    grid: { color: 'rgba(255, 255, 255, 0.05)' },
                                    ticks: { color: '#a1a1aa', font: { family: 'Inter' } }
                                },
                                x: {
                                    grid: { display: false },
                                    ticks: { color: '#a1a1aa', font: { family: 'Inter' } }
                                }
                            }
                        }
                    });
                }
                
                // 2. Sector Segment Doughnut Chart
                if (categoryCtx) {
                    const categories = data.categories.map(c => c.name);
                    const counts = data.categories.map(c => c.count);
                    
                    // Curated harmonic neon palettes matching dashboard
                    const colors = [
                        '#8b5cf6', // Violet (Shop Automation)
                        '#06b6d4', // Cyan (Real Estate)
                        '#ec4899', // Pink (Legal Agent)
                        '#f59e0b', // Amber (Health & Wellness)
                        '#10b981', // Emerald (E-Commerce Bot)
                        '#3b82f6'  // Blue
                    ];
                    
                    new Chart(categoryCtx.getContext('2d'), {
                        type: 'doughnut',
                        data: {
                            labels: categories,
                            datasets: [{
                                data: counts,
                                backgroundColor: colors.slice(0, categories.length),
                                borderWidth: 0,
                                hoverOffset: 4
                            }]
                        },
                        options: {
                            responsive: true,
                            maintainAspectRatio: false,
                            plugins: {
                                legend: { display: false } // Custom legend built in HTML
                            },
                            cutout: '78%'
                        }
                    });
                }
                
                // 3. Subscriptions Active Ratio Ring (Micro display)
                if (ratioCtx) {
                    const activeCount = data.subscription_ratio.active;
                    const inactiveCount = data.subscription_ratio.inactive;
                    
                    new Chart(ratioCtx.getContext('2d'), {
                        type: 'doughnut',
                        data: {
                            labels: ['Active AI Agents', 'Suspended Agents'],
                            datasets: [{
                                data: [activeCount, inactiveCount],
                                backgroundColor: ['#10b981', '#f43f5e'],
                                borderWidth: 0
                            }]
                        },
                        options: {
                            responsive: true,
                            maintainAspectRatio: false,
                            plugins: {
                                legend: { display: false } // Custom legend built in HTML
                            },
                            cutout: '78%'
                        }
                    });
                }
            })
            .catch(err => console.error("Error loading analytics data for charts: ", err));
    }
});
