/**
 * Main Application Module
 * Handles global app initialization and utilities
 */

document.addEventListener('DOMContentLoaded', function() {
    console.log('🤖 AI Chatbot Application loaded');
    
    // Initialize any page-specific functionality
    const page = window.location.pathname;
    
    // Home page - smooth scroll for feature cards
    if (page === '/' || page === '/home') {
        initHomePage();
    }
    
    // Check for Ollama availability
    checkOllamaStatus();
});

function initHomePage() {
    // Add smooth scroll animation for feature cards
    const observer = new IntersectionObserver((entries) => {
        entries.forEach((entry, index) => {
            if (entry.isIntersecting) {
                setTimeout(() => {
                    entry.target.style.opacity = '1';
                    entry.target.style.transform = 'translateY(0)';
                }, index * 100);
            }
        });
    }, { threshold: 0.1 });
    
    document.querySelectorAll('.feature-card').forEach((card, index) => {
        card.style.opacity = '0';
        card.style.transform = 'translateY(20px)';
        card.style.transition = `opacity 0.6s ease ${index * 0.1}s, transform 0.6s ease ${index * 0.1}s`;
        observer.observe(card);
    });
    
    // Animate stats numbers
    const statNumbers = document.querySelectorAll('.stat-number');
    statNumbers.forEach(stat => {
        const text = stat.textContent;
        const number = parseInt(text);
        if (!isNaN(number)) {
            animateNumber(stat, number);
        }
    });
}

function animateNumber(element, target) {
    const duration = 2000;
    const startTime = Date.now();
    
    function update() {
        const elapsed = Date.now() - startTime;
        const progress = Math.min(elapsed / duration, 1);
        const current = Math.floor(progress * target);
        element.textContent = current + '+';
        
        if (progress < 1) {
            requestAnimationFrame(update);
        } else {
            element.textContent = target + '+';
        }
    }
    
    const observer = new IntersectionObserver((entries) => {
        if (entries[0].isIntersecting) {
            update();
            observer.disconnect();
        }
    });
    observer.observe(element);
}

async function checkOllamaStatus() {
    try {
        const response = await fetch('/api/health');
        const data = await response.json();
        
        if (data.ollama === 'unavailable') {
            showToast(
                'Ollama is not running. Please start Ollama to use the AI features.',
                'warning',
                5000
            );
        }
    } catch (error) {
        console.warn('Health check failed:', error);
    }
}

// Service worker registration (optional)
if ('serviceWorker' in navigator) {
    // Uncomment to enable PWA support
    // navigator.serviceWorker.register('/sw.js');
}