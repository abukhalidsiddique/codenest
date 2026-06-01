/**
 * Lesson page JavaScript
 * Handles lesson completion marking via AJAX
 */

document.addEventListener('DOMContentLoaded', function() {
    const completeBtn = document.querySelector('.mark-complete-btn');
    if (completeBtn) {
        completeBtn.addEventListener('click', function(e) {
            e.preventDefault();
            const btn = this;
            const originalText = btn.textContent;
            
            // Disable button during request
            btn.disabled = true;
            btn.textContent = 'Marking...';
            
            fetch(btn.getAttribute('href'), {
                method: 'POST',
                headers: {
                    'X-CSRFToken': document.querySelector('[name=csrfmiddlewaretoken]').value,
                }
            })
            .then(response => response.json())
            .then(data => {
                if (data.success) {
                    // Update UI
                    btn.textContent = 'Completed ✓';
                    btn.classList.add('button--success', 'button--disabled');
                    btn.disabled = true;
                    
                    // Show completion message
                    const statusDiv = document.querySelector('.lesson-status .status-badge--pending');
                    if (statusDiv) {
                        statusDiv.innerHTML = '<span class="status-icon">✓</span> Completed';
                        statusDiv.classList.add('status-badge--completed');
                        statusDiv.classList.remove('status-badge--pending');
                    }
                    
                    // Show if course completed
                    if (data.course_completed) {
                        setTimeout(() => {
                            alert('Congratulations! You have completed this course. Your certificate is now available.');
                        }, 500);
                    }
                    
                    // Refresh page after 2 seconds to update sidebar
                    setTimeout(() => {
                        location.reload();
                    }, 2000);
                } else {
                    alert(data.error || 'Failed to mark complete');
                    btn.disabled = false;
                    btn.textContent = originalText;
                }
            })
            .catch(error => {
                console.error('Error:', error);
                alert('Error marking lesson complete');
                btn.disabled = false;
                btn.textContent = originalText;
            });
        });
    }
});