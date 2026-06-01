(function () {
    const counters = Array.from(document.querySelectorAll('.counter'));
    if (!counters.length) {
        return;
    }

    const animateCounter = (counter) => {
        const target = Number(counter.getAttribute('data-target')) || 1;
        const durationMs = 1300;
        const minValue = 1;
        const startTime = performance.now();

        const step = (timestamp) => {
            const progress = Math.min((timestamp - startTime) / durationMs, 1);
            const value = Math.floor(minValue + (target - minValue) * progress);
            counter.textContent = String(value);

            if (progress < 1) {
                window.requestAnimationFrame(step);
            } else {
                counter.textContent = String(target);
            }
        };

        window.requestAnimationFrame(step);
    };

    const observer = new IntersectionObserver(
        (entries) => {
            entries.forEach((entry) => {
                if (!entry.isIntersecting) {
                    return;
                }

                const counter = entry.target;
                animateCounter(counter);
                observer.unobserve(counter);
            });
        },
        {
            threshold: 0.35,
        }
    );

    counters.forEach((counter) => {
        counter.textContent = '1';
        observer.observe(counter);
    });
})();
