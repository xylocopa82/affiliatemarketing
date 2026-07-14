document.addEventListener('DOMContentLoaded', function () {
    const descriptionFields = document.querySelectorAll('textarea[data-toolbar="job-description"]');

    descriptionFields.forEach(function (field) {
        const toolbar = document.createElement('div');
        toolbar.className = 'job-description-toolbar';
        toolbar.innerHTML = [
            '<button type="button" data-action="bold" title="Bold"><strong>B</strong></button>',
            '<button type="button" data-action="italic" title="Italic"><em>I</em></button>',
            '<button type="button" data-action="bullet" title="Bullet list">•</button>',
            '<button type="button" data-action="heading" title="Heading">H</button>'
        ].join('');

        field.parentNode.insertBefore(toolbar, field);

        toolbar.querySelectorAll('button').forEach(function (button) {
            button.addEventListener('click', function () {
                const action = this.getAttribute('data-action');
                const start = field.selectionStart;
                const end = field.selectionEnd;
                const selected = field.value.substring(start, end) || 'text';

                let insertValue = selected;
                if (action === 'bold') {
                    insertValue = `**${selected}**`;
                } else if (action === 'italic') {
                    insertValue = `*${selected}*`;
                } else if (action === 'bullet') {
                    insertValue = `- ${selected}`;
                } else if (action === 'heading') {
                    insertValue = `### ${selected}`;
                }

                field.value = field.value.substring(0, start) + insertValue + field.value.substring(end);
                field.focus();
                const newCursor = start + insertValue.length;
                field.setSelectionRange(newCursor, newCursor);
            });
        });
    });
});
