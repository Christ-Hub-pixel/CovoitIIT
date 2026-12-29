document.addEventListener('DOMContentLoaded', () => {
    // Focus automatically on the first invalid form control if validation failed
    const firstInvalid = document.querySelector('.is-invalid');
    if (firstInvalid) {
        firstInvalid.focus();
    }

    // Auto-dismiss success alerts after 6 seconds
    const successAlerts = document.querySelectorAll('.alert-success.alert-dismissible');
    successAlerts.forEach((alertEl) => {
        setTimeout(() => {
            if (window.bootstrap && window.bootstrap.Alert) {
                const instance = window.bootstrap.Alert.getOrCreateInstance(alertEl);
                instance.close();
            }
        }, 6000);
    });
});
