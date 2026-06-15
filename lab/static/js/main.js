document.addEventListener('DOMContentLoaded', () => {
    // ── Theme Switcher ──
    const themeToggle = document.getElementById('theme-toggle');
    if (themeToggle) {
        themeToggle.addEventListener('click', () => {
            const currentTheme = document.documentElement.getAttribute('data-theme') || 'dark';
            const newTheme = currentTheme === 'dark' ? 'light' : 'dark';
            
            document.documentElement.setAttribute('data-theme', newTheme);
            localStorage.setItem('lab-theme', newTheme);
        });
    }

    // ── Auto-dismiss messages ──
    const alerts = document.querySelectorAll('.alert');
    alerts.forEach(alert => {
        setTimeout(() => {
            alert.style.transition = 'opacity 0.5s ease-out, transform 0.5s ease-out';
            alert.style.opacity = '0';
            alert.style.transform = 'translateY(-10px)';
            setTimeout(() => {
                alert.remove();
            }, 500);
        }, 4000);
    });
    // ── Toggle Show/Hide Password ──
    const togglePasswordBtn = document.getElementById('toggle-password-btn');
    const passwordInput = document.getElementById('id_password') || document.getElementById('login-password');
    if (togglePasswordBtn && passwordInput) {
        const eyeShow = togglePasswordBtn.querySelector('.eye-show');
        const eyeHide = togglePasswordBtn.querySelector('.eye-hide');
        
        togglePasswordBtn.addEventListener('click', () => {
            const isPassword = passwordInput.type === 'password';
            passwordInput.type = isPassword ? 'text' : 'password';
            
            if (isPassword) {
                eyeShow.style.display = 'none';
                eyeHide.style.display = 'block';
            } else {
                eyeShow.style.display = 'block';
                eyeHide.style.display = 'none';
            }
        });
    }
});
