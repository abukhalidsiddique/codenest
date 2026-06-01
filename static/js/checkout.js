/**
 * Checkout page JavaScript
 * Handles payment method switching and form validation
 */

document.addEventListener('DOMContentLoaded', function() {
    const paymentForm = document.getElementById('payment-form');
    const paymentMethodInputs = document.querySelectorAll('input[name="payment_method"]');
    const paymentDetailsContainer = document.getElementById('payment-details');

    // Payment detail panels
    const bkashDetails = document.getElementById('bkash-details');
    const nagadDetails = document.getElementById('nagad-details');
    const cardDetails = document.getElementById('card-details');

    // Show appropriate payment details based on selection
    function showPaymentDetails(method) {
        // Hide all
        bkashDetails.style.display = 'none';
        nagadDetails.style.display = 'none';
        cardDetails.style.display = 'none';

        // Show selected
        switch(method) {
            case 'bkash':
                bkashDetails.style.display = 'block';
                break;
            case 'nagad':
                nagadDetails.style.display = 'block';
                break;
            case 'card':
                cardDetails.style.display = 'block';
                break;
        }
    }

    // Initialize
    if (paymentMethodInputs.length > 0) {
        showPaymentDetails(paymentMethodInputs[0].value);

        paymentMethodInputs.forEach(input => {
            input.addEventListener('change', function() {
                if (this.checked) {
                    showPaymentDetails(this.value);
                }
            });
        });
    }

    // Form validation
    if (paymentForm) {
        paymentForm.addEventListener('submit', function(e) {
            const customerName = document.getElementById('customer_name').value.trim();
            const customerPhone = document.getElementById('customer_phone').value.trim();
            const customerEmail = document.getElementById('customer_email').value.trim();

            if (!customerName || !customerPhone || !customerEmail) {
                e.preventDefault();
                alert('Please fill in all required fields.');
                return false;
            }

            // Validate Bangladeshi phone number (simple validation)
            const phoneRegex = /^01[3-9]\d{8}$/;
            if (!phoneRegex.test(customerPhone.replace(/\s/g, ''))) {
                e.preventDefault();
                alert('Please enter a valid Bangladeshi mobile number (e.g., 017XXXXXXXX)');
                return false;
            }

            // Validate email
            const emailRegex = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
            if (!emailRegex.test(customerEmail)) {
                e.preventDefault();
                alert('Please enter a valid email address.');
                return false;
            }

            // Show processing state
            const submitBtn = paymentForm.querySelector('.payment-submit');
            const originalText = submitBtn.innerHTML;
            submitBtn.innerHTML = 'Processing...';
            submitBtn.disabled = true;

            // Re-enable after 5 seconds max (fallback)
            setTimeout(() => {
                submitBtn.innerHTML = originalText;
                submitBtn.disabled = false;
            }, 10000);
        });
    }

    // Format card number input
    const cardNumberInput = document.getElementById('card_number');
    if (cardNumberInput) {
        cardNumberInput.addEventListener('input', function(e) {
            let value = e.target.value.replace(/\s/g, '');
            let formattedValue = value.match(/.{1,4}/g)?.join(' ') || value;
            e.target.value = formattedValue;
        });
    }

    // Format expiry date
    const cardExpiryInput = document.getElementById('card_expiry');
    if (cardExpiryInput) {
        cardExpiryInput.addEventListener('input', function(e) {
            let value = e.target.value.replace(/\D/g, '');
            if (value.length >= 2) {
                value = value.slice(0, 2) + '/' + value.slice(2, 4);
            }
            e.target.value = value;
        });
    }

    // CVV numeric only
    const cardCvvInput = document.getElementById('card_cvv');
    if (cardCvvInput) {
        cardCvvInput.addEventListener('input', function(e) {
            e.target.value = e.target.value.replace(/\D/g, '');
        });
    }
});