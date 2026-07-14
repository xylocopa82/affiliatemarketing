document.addEventListener('DOMContentLoaded', () => {
    const carousel = document.querySelector('.carousel');
    const slides = document.querySelectorAll('.carousel article');
    if (!carousel || !slides.length) return;

    let currentIndex = 0;
    let isPaused = false;

    const showSlide = (index) => {
        currentIndex = (index + slides.length) % slides.length;
        slides.forEach((slide, slideIndex) => {
            slide.classList.toggle('is-active', slideIndex === currentIndex);
        });
    };

    document.querySelectorAll('[data-carousel-slide]').forEach((button) => {
        button.addEventListener('click', () => showSlide(Number(button.dataset.carouselSlide)));
    });

    carousel.addEventListener('mouseenter', () => { isPaused = true; });
    carousel.addEventListener('mouseleave', () => { isPaused = false; });

    let startX = 0;
    carousel.addEventListener('touchstart', (event) => {
        startX = event.touches[0].clientX;
    }, { passive: true });
    carousel.addEventListener('touchend', (event) => {
        const deltaX = event.changedTouches[0].clientX - startX;
        if (deltaX > 50) showSlide(currentIndex - 1);
        if (deltaX < -50) showSlide(currentIndex + 1);
    }, { passive: true });

    window.setInterval(() => {
        if (!isPaused) showSlide(currentIndex + 1);
    }, 5000);
});
