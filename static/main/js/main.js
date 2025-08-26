
// submitting loader js 
const fullPageLoader = document.getElementById('full-page-loader');

// Show loader function
function showLoader() {
    fullPageLoader.style.display = 'flex';
    document.body.style.overflow = 'hidden';
}

// Hide loader function
function hideLoader() {
    fullPageLoader.style.display = 'none';
    document.body.style.overflow = '';
}