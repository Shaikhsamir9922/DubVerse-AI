
const input = document.getElementById('video');
const title = document.getElementById('fileTitle');
const meta = document.getElementById('fileMeta');
const form = document.getElementById('dubForm');
const statusBox = document.getElementById('status');
const submit = document.getElementById('submit');

input.addEventListener('change', () => {
    const f = input.files[0];

    if (f) {
        title.textContent = f.name;
        meta.textContent = (f.size / 1024 / 1024).toFixed(1) + ' MB · ready to upload';
    }
});

form.addEventListener('submit', async e => {
    e.preventDefault();

    if (!input.files.length) return;

    submit.disabled = true;
    submit.textContent = 'Uploading video…';
    statusBox.textContent = 'Sending your video securely to your deployed server…';

    try {
        const data = new FormData(form);

        data.set(
            'lip_sync',
            document.getElementById('lip').checked ? 'true' : 'false'
        );

        const r = await fetch('/api/dub', {
            method: 'POST',
            body: data
        });

        const result = await r.json();

        if (!r.ok) {
            throw new Error(result.detail || 'Upload failed');
        }

        const job = result.job || result;

        if (!job.job_id) {
            throw new Error('Server did not return a Job ID.');
        }

        statusBox.textContent =
            'Upload received! ' +
            (job.message || 'Your job has been created.') +
            ' Job ID: ' + job.job_id;

    } catch (err) {
        statusBox.textContent = 'Could not submit: ' + err.message;
    } finally {
        submit.disabled = false;
        submit.innerHTML = 'Prepare my dubbed video <span>→</span>';
    }
});
