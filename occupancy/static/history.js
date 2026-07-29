function formatTime(timestamp) {
  if (!timestamp) {
    return '—';
  }

  const separator = timestamp.includes('T') ? 'T' : ' ';
  const time = timestamp.split(separator)[1];

  return time ? time.slice(0, 5) : '—';
}

function formatDate(date) {
  return new Date(`${date}T00:00:00`).toLocaleDateString('en-GB', {
    day: '2-digit',
    month: 'short',
    year: 'numeric'
  });
}

function formatDuration(minutes) {
  if (minutes === null) {
    return 'In progress';
  }

  const hours = Math.floor(minutes / 60);
  const remainingMinutes = minutes % 60;

  return `${hours}h ${remainingMinutes}m`;
}

function getDisplayStatus(visit) {
  if (visit.status === 'IN_PROGRESS') {
    return {
      label: 'IN',
      cssClass: 'IN'
    };
  }

  if (visit.checkout_source === 'AUTO') {
    return {
      label: 'AUTO OUT',
      cssClass: 'AUTO'
    };
  }

  return {
    label: 'OUT',
    cssClass: 'OUT'
  };
}

function addCell(row, value) {
  const cell = document.createElement('td');
  cell.textContent = value;
  row.appendChild(cell);
}

function createMessageRow(message) {
  const row = document.createElement('tr');
  const cell = document.createElement('td');

  cell.colSpan = 6;
  cell.className = 'history-message';
  cell.textContent = message;

  row.appendChild(cell);
  return row;
}

function renderVisits(visits) {
  const body = document.getElementById('history-body');
  const empty = document.getElementById('history-empty');

  body.replaceChildren();
  empty.hidden = visits.length !== 0;

  if (visits.length === 0) {
    return;
  }

  visits.forEach(visit => {
    const row = document.createElement('tr');
    const displayStatus = getDisplayStatus(visit);

    addCell(row, visit.name);
    addCell(row, formatDate(visit.date));
    addCell(row, formatTime(visit.check_in));
    addCell(row, formatTime(visit.check_out));
    addCell(row, formatDuration(visit.duration_minutes));

    const statusCell = document.createElement('td');
    const statusBadge = document.createElement('span');

    statusBadge.className = `tag ${displayStatus.cssClass}`;
    statusBadge.textContent = displayStatus.label;

    statusCell.appendChild(statusBadge);
    row.appendChild(statusCell);
    body.appendChild(row);
  });
}

function setActivePeriod(selectedButton) {
  document.querySelectorAll('.period-button').forEach(button => {
    const isActive = button === selectedButton;

    button.classList.toggle('active', isActive);
    button.setAttribute('aria-pressed', String(isActive));
  });
}

function setButtonsDisabled(disabled) {
  document.querySelectorAll('.period-button').forEach(button => {
    button.disabled = disabled;
  });
}

async function loadHistory(period = 'today') {
  const body = document.getElementById('history-body');
  const empty = document.getElementById('history-empty');

  body.replaceChildren(createMessageRow('Loading history…'));
  empty.hidden = true;
  setButtonsDisabled(true);

  try {
    const response = await fetch(
      `/api/history?period=${encodeURIComponent(period)}`
    );

    if (!response.ok) {
      throw new Error(`History request failed: ${response.status}`);
    }

    const data = await response.json();
    renderVisits(data.visits);
  } catch (error) {
    console.error(error);

    body.replaceChildren();
    empty.textContent = 'Unable to load attendance history.';
    empty.hidden = false;
  } finally {
    setButtonsDisabled(false);
  }
}

document.querySelectorAll('.period-button').forEach(button => {
  button.addEventListener('click', () => {
    setActivePeriod(button);
    loadHistory(button.dataset.period);
  });
});

loadHistory('today');



