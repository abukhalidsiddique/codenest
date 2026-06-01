// Dashboard-specific functionality

// Auto-dismiss welcome header after 5 seconds
document.addEventListener('DOMContentLoaded', function() {
    const dismissHeader = document.querySelector('[data-dismiss-header]');
    if (!dismissHeader) return;

    const closeBtn = dismissHeader.querySelector('[data-close-header]');
    
    // Handle manual close
    if (closeBtn) {
        closeBtn.addEventListener('click', function(e) {
            e.preventDefault();
            dismissHeader.style.transition = 'all 0.3s ease-out';
            dismissHeader.style.opacity = '0';
            dismissHeader.style.transform = 'translateY(-10px)';
            setTimeout(() => {
                dismissHeader.style.display = 'none';
            }, 300);
        });
    }

    // Auto-dismiss after 5 seconds
    setTimeout(function() {
        if (dismissHeader && dismissHeader.style.display !== 'none') {
            dismissHeader.style.transition = 'all 0.3s ease-out';
            dismissHeader.style.opacity = '0';
            dismissHeader.style.transform = 'translateY(-10px)';
            setTimeout(() => {
                dismissHeader.style.display = 'none';
            }, 300);
        }
    }, 5000);
});
