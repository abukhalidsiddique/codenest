document.addEventListener('DOMContentLoaded', function () {
    const form = document.querySelector('.dashboard-page form');
    if (!form) return;

    const instructorSelect = form.querySelector('select[name="instructor"]');
    const additionalSelect = form.querySelector('select[name="additional_instructors"]');
    const picker = form.querySelector('[data-instructor-picker]');
    const selectedList = form.querySelector('[data-selected-list]');
    const choiceList = form.querySelector('[data-choice-list]');

    if (!instructorSelect || !additionalSelect || !picker || !selectedList || !choiceList) return;

    additionalSelect.classList.add('instructor-picker__native');

    function getOptions() {
        return Array.from(additionalSelect.options).map(function (opt) {
            return {
                value: opt.value,
                label: opt.textContent.trim(),
                selected: opt.selected,
                disabled: opt.disabled
            };
        });
    }

    function syncInstructorExclusion() {
        const selectedInstructor = instructorSelect.value;
        Array.from(additionalSelect.options).forEach(function (opt) {
            const isMainInstructor = selectedInstructor && opt.value === selectedInstructor;
            opt.disabled = !!isMainInstructor;
            if (isMainInstructor) opt.selected = false;
        });
    }

    function renderChoices() {
        const options = getOptions();
        choiceList.innerHTML = '';

        options.forEach(function (option) {
            const button = document.createElement('button');
            button.type = 'button';
            button.className = 'instructor-choice';
            if (option.selected) button.classList.add('is-selected');
            if (option.disabled) button.classList.add('is-disabled');
            button.dataset.value = option.value;
            button.textContent = option.label;
            button.disabled = option.disabled;
            button.addEventListener('click', function () {
                const target = Array.from(additionalSelect.options).find(function (opt) {
                    return opt.value === option.value;
                });
                if (!target || target.disabled) return;
                target.selected = !target.selected;
                render();
            });
            choiceList.appendChild(button);
        });
    }

    function renderSelected() {
        const selected = Array.from(additionalSelect.selectedOptions);
        selectedList.innerHTML = '';

        if (!selected.length) {
            const empty = document.createElement('span');
            empty.className = 'instructor-picker__empty';
            empty.textContent = 'No additional instructor selected.';
            selectedList.appendChild(empty);
            return;
        }

        selected.forEach(function (opt) {
            const chip = document.createElement('span');
            chip.className = 'instructor-chip';
            chip.textContent = opt.textContent.trim();

            const remove = document.createElement('button');
            remove.type = 'button';
            remove.className = 'instructor-chip__remove';
            remove.setAttribute('aria-label', 'Remove ' + opt.textContent.trim());
            remove.textContent = 'x';
            remove.addEventListener('click', function () {
                opt.selected = false;
                render();
            });

            chip.appendChild(remove);
            selectedList.appendChild(chip);
        });
    }

    function render() {
        syncInstructorExclusion();
        renderChoices();
        renderSelected();
    }

    instructorSelect.addEventListener('change', render);
    render();
});
