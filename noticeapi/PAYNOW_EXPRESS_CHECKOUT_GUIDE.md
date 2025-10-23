# Implementing Paynow Express Checkout: A Complete Guide

This guide explains how to implement Paynow mobile money express checkout in a Django application using the Paynow SDK. We'll cover both the backend implementation and frontend interface.

## Table of Contents
1. [Prerequisites](#prerequisites)
2. [Backend Implementation](#backend-implementation)
3. [Frontend Implementation](#frontend-implementation)
4. [Integration Steps](#integration-steps)
5. [Testing & Troubleshooting](#testing--troubleshooting)

## Prerequisites

1. Django project setup
2. Paynow SDK (included in project or installed via pip)
3. Paynow Integration ID and Key from [Paynow Zimbabwe](https://www.paynow.co.zw/)
4. Basic understanding of Django views, models, and templates

## Backend Implementation

### 1. Paynow Utils Module (paynow_utils.py)

```python
"""Paynow express checkout helper using the bundled Paynow SDK."""

from typing import Tuple, Optional
import os
from django.conf import settings
import logging

logger = logging.getLogger(__name__)

try:
    from paynow.model import Paynow, Payment as PaynowPayment
except Exception:
    Paynow = None
    PaynowPayment = None

def _get_paynow_client() -> Optional[Paynow]:
    """Create a configured Paynow client from environment/settings."""
    if Paynow is None:
        return None

    integration_id = os.getenv('PAYNOW_ID') or getattr(settings, 'PAYNOW_INTEGRATION_ID', '')
    integration_key = os.getenv('PAYNOW_KEY') or getattr(settings, 'PAYNOW_INTEGRATION_KEY', '')
    return_url = os.getenv('PAYNOW_RETURN_URL') or getattr(settings, 'PAYNOW_RETURN_URL', '')
    result_url = os.getenv('PAYNOW_RESULT_URL') or getattr(settings, 'PAYNOW_RESULT_URL', '')

    if not integration_id or not integration_key:
        return None

    return Paynow(integration_id, integration_key, return_url, result_url)

def initiate_mobile_checkout(reference: str, amount: float, auth_email: str, phone: str, method: str) -> Tuple[bool, str, Optional[dict]]:
    """Initiate an express (mobile) checkout with Paynow."""
    if Paynow is None:
        logger.error('Paynow SDK not importable')
        return False, 'Paynow SDK not importable', None

    client = _get_paynow_client()
    if client is None:
        logger.error('Paynow credentials not found')
        return False, 'Paynow credentials missing', None

    try:
        payment = client.create_payment(reference, auth_email)
        payment.add('Payment', float(amount))

        response = client.send_mobile(payment, phone, method.lower())

        if not getattr(response, 'success', False):
            return False, getattr(response, 'error', 'Paynow initiation failed'), None

        meta = {
            'poll_url': getattr(response, 'poll_url', None),
            'paynow_reference': response.data.get('paynowreference') if getattr(response, 'data', None) else None,
            'instructions': getattr(response, 'instruction', getattr(response, 'instructions', None))
        }

        return True, 'Initiated', meta

    except Exception as e:
        logger.exception('Error initiating mobile checkout')
        return False, str(e), None

def check_transaction_status(poll_url: str) -> Tuple[bool, str, Optional[dict]]:
    """Check transaction status using the Paynow poll URL."""
    if Paynow is None:
        return False, 'Paynow SDK not importable', None

    client = _get_paynow_client()
    if client is None:
        return False, 'Paynow credentials missing', None

    try:
        status = client.check_transaction_status(poll_url)

        status_dict = {
            'paid': getattr(status, 'paid', False),
            'status': getattr(status, 'status', ''),
            'amount': getattr(status, 'amount', None),
            'reference': getattr(status, 'reference', None),
            'paynow_reference': getattr(status, 'paynow_reference', None) 
        }

        return True, 'OK', status_dict
    except Exception as e:
        return False, str(e), None
```

### 2. Express Checkout Views (views.py)

```python
@login_required
def express_checkout(request, payment_type, payment_id):
    """Display the express checkout form."""
    user = request.user

    if payment_type == 'subscription':
        payment = get_object_or_404(Payment, id=payment_id, user=user)
    else:
        payment = get_object_or_404(CartPayment, id=payment_id, user=user)

    if payment.status not in ['pending', 'processing']:
        messages.info(request, 'This payment is not available for express checkout.')
        return redirect('dashboard')

    context = {
        'amount': payment.amount,
        'payment_type': payment_type,
        'payment_id': payment_id,
    }
    return render(request, 'main/express_checkout.html', context)

@login_required
@require_POST
def express_checkout_submit(request, payment_type, payment_id):
    """Handle mobile money payment submission."""
    user = request.user
    provider = request.POST.get('provider')
    phone = request.POST.get('phone', '').strip()

    if provider not in ['ecocash', 'onemoney']:
        messages.error(request, 'Unsupported provider selected.')
        return redirect('dashboard')

    if not phone or not phone.replace('+', '').isdigit() or len(phone) < 7:
        messages.error(request, 'Invalid phone number.')
        return redirect('express_checkout', payment_type=payment_type, payment_id=payment_id)

    if payment_type == 'subscription':
        payment = get_object_or_404(Payment, id=payment_id, user=user)
    else:
        payment = get_object_or_404(CartPayment, id=payment_id, user=user)

    reference = payment.transaction_id
    auth_email = user.email or user.username

    success, message, meta = paynow_utils.initiate_mobile_checkout(
        reference, float(payment.amount), auth_email, phone, provider
    )

    if not success:
        messages.error(request, f'Payment initiation failed: {message}')
        return redirect('express_checkout', payment_type=payment_type, payment_id=payment_id)

    # Save Paynow response data
    if meta:
        payment.paynow_poll_url = meta.get('poll_url')
        payment.paynow_reference = meta.get('paynow_reference')
        payment.paynow_status_response = str(meta.get('instructions'))
        
    payment.status = 'processing'
    payment.paynow_payment_method = provider
    payment.paynow_phone_number = phone
    payment.save()

    return redirect('express_checkout_wait', payment_type=payment_type, payment_id=payment.id)

@login_required
def express_checkout_wait(request, payment_type, payment_id):
    """Show wait page while payment processes."""
    user = request.user
    if payment_type == 'subscription':
        payment = get_object_or_404(Payment, id=payment_id, user=user)
    else:
        payment = get_object_or_404(CartPayment, id=payment_id, user=user)

    context = {
        'amount': payment.amount,
        'payment_type': payment_type,
        'payment_id': payment_id,
    }
    return render(request, 'main/express_checkout_wait.html', context)
```

## Frontend Implementation 

### 1. Express Checkout Form (express_checkout.html)

```html
{% extends 'main/base.html' %}
{% load static %}

{% block title %}Payment Method - Secure Checkout{% endblock %}

{% block content %}
<div class="checkout-container">
  <div class="checkout-content">
    <form id="expressCheckoutForm" method="post" action="{% url 'express_checkout_submit' payment_type payment_id %}">
      {% csrf_token %}
      
      <!-- Mobile Money Options -->
      <div class="mobile-money-section">
        <h3 class="section-title">Mobile Money Payment</h3>
        
        <!-- Ecocash Option -->
        <div class="mobile-option">
          <input type="radio" name="provider" id="provider-ecocash" value="ecocash" required checked>
          <label for="provider-ecocash" class="mobile-label">
            <div class="mobile-icon">
              <img src="{% static 'images/ecocash-logo.png' %}" alt="Ecocash">
            </div>
            <div class="mobile-info">
              <span class="mobile-name">Ecocash</span>
              <span class="mobile-desc">Pay with Ecocash</span>
            </div>
          </label>
        </div>
        
        <!-- OneMoney Option -->
        <div class="mobile-option">
          <input type="radio" name="provider" id="provider-onemoney" value="onemoney" required>
          <label for="provider-onemoney" class="mobile-label">
            <div class="mobile-icon">
              <img src="{% static 'images/onemoney-logo.png' %}" alt="OneMoney">
            </div>
            <div class="mobile-info">
              <span class="mobile-name">OneMoney</span>
              <span class="mobile-desc">Pay with OneMoney</span>
            </div>
          </label>
        </div>
      </div>

      <!-- Mobile Number Input -->
      <div class="input-group">
        <label for="phone">Mobile Number*</label>
        <input type="tel" name="phone" id="phone" required pattern="[0-9+]{7,15}" 
               placeholder="0777123456">
        <div class="input-help">
          Enter the number in local format (eg 0777xxxxxx)
        </div>
      </div>

      <!-- Error Display -->
      <div id="errorAlert" class="error-alert" style="display:none;">
        <span id="errorMessage"></span>
      </div>

      <!-- Order Summary -->
      <div class="order-summary">
        <div class="summary-item">
          <span class="order-total">Total: ${{ amount }}</span>
        </div>
      </div>

      <!-- Submit Button -->
      <button type="submit" id="submitButton" class="submit-button">
        Place Order
      </button>
    </form>
  </div>
</div>
{% endblock %}

{% block extra_js %}
<script>
$(document).ready(function() {
  const form = $('#expressCheckoutForm');
  const errorAlert = $('#errorAlert');
  const errorMessage = $('#errorMessage');
  const submitButton = $('#submitButton');
  
  // Phone validation
  $('#phone').on('input', function() {
    const phone = $(this).val();
    const pattern = /^[0-9+]{7,15}$/;
    
    if (phone && !pattern.test(phone)) {
      showError('Please enter a valid phone number');
    } else {
      hideError();
    }
  });
  
  // Form submission
  form.on('submit', function(e) {
    const phone = $('#phone').val();
    const pattern = /^[0-9+]{7,15}$/;
    
    if (!pattern.test(phone)) {
      e.preventDefault();
      showError('Please enter a valid phone number.');
      return;
    }
    
    submitButton.prop('disabled', true);
    submitButton.html('<i class="fas fa-spinner fa-spin"></i> Processing...');
  });
  
  function showError(message) {
    errorMessage.text(message);
    errorAlert.show();
    $('#phone').addClass('error');
  }
  
  function hideError() {
    errorAlert.hide();
    $('#phone').removeClass('error');
  }
});
</script>
{% endblock %}
```

### 2. Wait/Status Page (express_checkout_wait.html)

```html
{% extends 'main/base.html' %}
{% load static %}

{% block title %}Processing Payment{% endblock %}

{% block content %}
<div class="wait-container text-center">
  <h2>Processing Your Payment</h2>
  
  <div class="countdown-section">
    <p>Please complete the payment on your phone.</p>
    <p>This page will update automatically in <span id="countdown">30</span> seconds</p>
    <div class="progress">
      <div id="progressBar" class="progress-bar" role="progressbar" style="width: 100%"></div>
    </div>
  </div>

  <div id="statusSection" class="status-section">
    <div class="spinner-border text-primary" role="status">
      <span class="visually-hidden">Loading...</span>
    </div>
    <p id="statusMessage">Checking payment status...</p>
  </div>
</div>

{% endblock %}

{% block extra_js %}
<script>
document.addEventListener('DOMContentLoaded', function() {
  const countdownEl = document.getElementById('countdown');
  const progressBar = document.getElementById('progressBar');
  const statusMessage = document.getElementById('statusMessage');
  let timeLeft = 30; // 30 second countdown
  
  function updateCountdown() {
    countdownEl.textContent = timeLeft;
    const progress = (timeLeft / 30) * 100;
    progressBar.style.width = progress + '%';
    
    if (timeLeft <= 0) {
      checkPaymentStatus();
    } else {
      timeLeft--;
      setTimeout(updateCountdown, 1000);
    }
  }
  
  function checkPaymentStatus() {
    fetch(`/check-payment-status/{{ payment_id }}`)
      .then(response => response.json())
      .then(data => {
        if (data.status === 'completed') {
          statusMessage.textContent = 'Payment successful! Redirecting...';
          window.location.href = '/dashboard/';
        } else if (data.status === 'failed') {
          statusMessage.textContent = 'Payment failed. Please try again.';
          setTimeout(() => window.location.href = '/dashboard/', 3000);
        } else {
          // Still processing - restart countdown
          timeLeft = 30;
          updateCountdown();
        }
      })
      .catch(error => {
        console.error('Error checking status:', error);
        statusMessage.textContent = 'Error checking status. Please check your dashboard.';
        setTimeout(() => window.location.href = '/dashboard/', 3000);
      });
  }
  
  // Start the countdown
  updateCountdown();
});
</script>
{% endblock %}
```

## Integration Steps

1. **Environment Setup**
   ```
   # .env file
   PAYNOW_ID=your_integration_id
   PAYNOW_KEY=your_integration_key
   PAYNOW_RETURN_URL=https://your-domain.com/payment-return/
   PAYNOW_RESULT_URL=https://your-domain.com/payment-callback/
   ```

2. **URLs Configuration**
   ```python
   # urls.py
   path('express-checkout/<str:payment_type>/<int:payment_id>/', views.express_checkout, name='express_checkout'),
   path('express-checkout-submit/<str:payment_type>/<int:payment_id>/', views.express_checkout_submit, name='express_checkout_submit'),
   path('express-checkout-wait/<str:payment_type>/<int:payment_id>/', views.express_checkout_wait, name='express_checkout_wait'),
   path('check-payment-status/<int:payment_id>/', views.check_payment_status_view, name='check_payment_status'),
   ```

3. **Payment Model Fields**
   ```python
   # models.py - Add to your Payment model
   paynow_poll_url = models.URLField(max_length=500, blank=True, null=True)
   paynow_reference = models.CharField(max_length=100, blank=True, null=True)
   paynow_payment_method = models.CharField(max_length=50, blank=True, null=True)
   paynow_phone_number = models.CharField(max_length=50, blank=True, null=True)
   paynow_status_response = models.TextField(blank=True, null=True)
   ```

4. **Static Files**
   - Add provider logos (ecocash-logo.png, onemoney-logo.png) to your static/images directory
   - Include Font Awesome for icons
   - Add the CSS styles from the HTML templates to your stylesheet

## Testing & Troubleshooting

1. **Test Environment**
   - Use Paynow test integration credentials
   - Test with both Ecocash and OneMoney
   - Verify status updates and redirects

2. **Common Issues**
   - Invalid phone number format
   - Missing Paynow credentials
   - Network timeouts during status checks
   - Status polling interval too short/long

3. **Debugging Tips**
   - Check browser console for JavaScript errors
   - Monitor server logs for Paynow API responses
   - Verify payment status updates in database
   - Test both success and failure scenarios

## Security Considerations

1. **User Authentication**
   - All checkout views require login
   - Verify payment ownership before processing
   - Use CSRF protection on forms

2. **Data Validation**
   - Validate phone numbers server-side
   - Sanitize payment amounts
   - Verify payment status changes

3. **Environment Security**
   - Keep Paynow credentials secure
   - Use HTTPS for all payment URLs
   - Implement rate limiting on status checks

## Customization Options

1. **UI Customization**
   - Modify CSS styles for branding
   - Add custom payment instructions
   - Customize status messages

2. **Functionality Extensions**
   - Add payment receipt generation
   - Implement email notifications
   - Add transaction history

3. **Integration Options**
   - Support additional payment methods
   - Custom status checking logic
   - Alternative success/failure flows

This implementation provides a secure and user-friendly mobile money checkout experience using Paynow Zimbabwe's payment gateway. Follow the security considerations and testing guidelines for a robust implementation.