(function () {
    var toggleButtons = document.querySelectorAll('[data-password-toggle]');

    if (!toggleButtons.length) {
        return;
    }

    toggleButtons.forEach(function (button) {
        button.addEventListener('click', function () {
            var targetId = button.getAttribute('data-password-target');
            var input = document.getElementById(targetId);

            if (!input) {
                return;
            }

            var isPassword = input.type === 'password';
            input.type = isPassword ? 'text' : 'password';
            button.textContent = isPassword ? 'Hide' : 'Show';
            button.setAttribute('aria-pressed', isPassword ? 'true' : 'false');
            button.setAttribute('aria-label', isPassword ? 'Hide password' : 'Show password');
        });
    });
})();
