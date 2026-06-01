document.addEventListener('DOMContentLoaded', function() {
    // Tab functionality for course detail page
    const tabButtons = document.querySelectorAll('.course-detail__tab');
    const tabPanels = document.querySelectorAll('.course-detail__panel');

    if (tabButtons.length === 0 || tabPanels.length === 0) return;

    tabButtons.forEach(button => {
        button.addEventListener('click', function() {
            const tabName = this.getAttribute('data-tab');
            
            // Remove active class from all buttons and panels
            tabButtons.forEach(btn => {
                btn.classList.remove('active');
                btn.setAttribute('aria-selected', 'false');
            });
            tabPanels.forEach(panel => {
                panel.classList.remove('active');
            });

            // Add active class to clicked button and corresponding panel
            this.classList.add('active');
            this.setAttribute('aria-selected', 'true');
            
            const activePanel = document.querySelector(`[id="${tabName}-panel"]`);
            if (activePanel) {
                activePanel.classList.add('active');
            }
        });
    });
});
