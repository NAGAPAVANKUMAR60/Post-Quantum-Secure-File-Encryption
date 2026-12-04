document.querySelectorAll('.file-form').forEach((form) => {
  const input = form.querySelector('input[type="file"]');
  const selected = form.querySelector('.selected');
  const message = form.querySelector('.message');
  const button = form.querySelector('button');

  input.addEventListener('change', () => {
    selected.textContent = input.files[0]?.name || '';
    message.textContent = '';
    message.className = 'message';
  });

  form.addEventListener('submit', async (event) => {
    event.preventDefault();
    if (!input.files.length) return;
    const file = input.files[0];
    const action = form.dataset.action;
    const body = new FormData();
    body.append('file', file);
    button.disabled = true;
    message.className = 'message';
    message.textContent = action === 'encrypt' ? 'Encrypting and saving a local encrypted copy…' : 'Verifying and decrypting…';
    try {
      const response = await fetch(`/api/${action}`, { method: 'POST', body });
      if (!response.ok) {
        const error = await response.json();
        throw new Error(error.error || 'The operation could not be completed.');
      }
      const blob = await response.blob();
      const fallback = action === 'encrypt' ? `${file.name}.pqef` : 'decrypted-file.bin';
      const outputName = response.headers.get('X-Download-Filename') || fallback;
      const url = URL.createObjectURL(blob);
      const link = document.createElement('a');
      link.href = url;
      link.download = outputName;
      document.body.appendChild(link);
      link.click();
      link.remove();
      URL.revokeObjectURL(url);
      message.className = 'message success';
      message.textContent = action === 'encrypt' ? 'Encrypted download started. A copy is saved locally.' : 'File authenticated. Your restored download has started.';
    } catch (error) {
      message.className = 'message error';
      message.textContent = error.message;
    } finally {
      button.disabled = false;
    }
  });
});

const demoButton = document.querySelector('#run-demo');
const demoOutput = document.querySelector('#demo-output');
demoButton.addEventListener('click', async () => {
  demoButton.disabled = true;
  demoButton.firstChild.textContent = 'Simulating… ';
  demoOutput.hidden = false;
  demoOutput.textContent = 'Running a local two-qubit circuit…';
  try {
    const response = await fetch('/api/qiskit-demo', { method: 'POST' });
    const result = await response.json();
    if (!response.ok) throw new Error(result.error || 'Qiskit demo failed.');
    demoOutput.textContent = `${result.circuit}\nMeasurement counts: ${JSON.stringify(result.counts)}\n\n${result.explanation}`;
  } catch (error) {
    demoOutput.textContent = error.message;
  } finally {
    demoButton.disabled = false;
    demoButton.firstChild.textContent = 'Run Qiskit demo ';
  }
});
