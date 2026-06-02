// Detail panel — shown when an application is clicked.
// Displays the full timeline and lets you add a manual note.

import { useEffect, useState } from 'react';
import { api } from '../api.js';
import { StatusBadge } from './StatusBadge.jsx';

export function ApplicationDetail({ applicationId, onClose, onChanged }) {
  const [app, setApp] = useState(null);
  const [newNote, setNewNote] = useState('');
  const [loading, setLoading] = useState(true);

  const refresh = async () => {
    setLoading(true);
    try {
      setApp(await api.getApplication(applicationId));
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    refresh();
  }, [applicationId]);

  const handleAddNote = async () => {
    if (!newNote.trim()) return;
    try {
      await api.addNote(applicationId, newNote.trim());
      setNewNote('');
      await refresh();
      onChanged();
    } catch (err) {
      alert(`Failed: ${err.message}`);
    }
  };

  if (loading) {
    return <div className="bg-white p-6 rounded-lg shadow-sm">Loading...</div>;
  }
  if (!app) return null;

  return (
    <div className="bg-white rounded-lg shadow-sm border border-gray-200 p-6">
      <div className="flex justify-between items-start mb-4">
        <div>
          <h2 className="text-xl font-semibold text-gray-900">{app.company}</h2>
          <p className="text-gray-600">{app.role}</p>
          <div className="mt-2"><StatusBadge status={app.current_status} /></div>
        </div>
        <button onClick={onClose} className="text-gray-400 hover:text-gray-600 text-2xl leading-none">×</button>
      </div>

      {(app.location || app.url || app.salary_range) && (
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-2 text-sm text-gray-600 mb-4 pb-4 border-b border-gray-100">
          {app.location     && <div><span className="font-medium text-gray-500">Location:</span> {app.location}</div>}
          {app.salary_range && <div><span className="font-medium text-gray-500">Salary:</span> {app.salary_range}</div>}
          {app.url          && <div className="sm:col-span-2"><span className="font-medium text-gray-500">URL:</span> <a href={app.url} target="_blank" rel="noopener noreferrer" className="text-blue-600 hover:underline truncate">{app.url}</a></div>}
        </div>
      )}

      {app.notes && (
        <div className="mb-4 pb-4 border-b border-gray-100">
          <div className="text-xs font-medium text-gray-500 uppercase mb-1">Notes</div>
          <p className="text-sm text-gray-700 whitespace-pre-wrap">{app.notes}</p>
        </div>
      )}

      <div>
        <h3 className="text-sm font-medium text-gray-900 mb-3">Timeline</h3>
        <div className="space-y-3">
          {app.timeline.map((event) => (
            <TimelineItem key={event.id} event={event} />
          ))}
        </div>

        <div className="mt-4 pt-4 border-t border-gray-100">
          <textarea
            value={newNote}
            onChange={(e) => setNewNote(e.target.value)}
            placeholder="Add a note about this application..."
            rows={2}
            className="w-full px-3 py-2 border border-gray-300 rounded-md text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
          />
          <button
            onClick={handleAddNote}
            disabled={!newNote.trim()}
            className="mt-2 bg-gray-800 hover:bg-gray-900 disabled:bg-gray-300 text-white text-sm font-medium py-1.5 px-3 rounded"
          >
            Add Note
          </button>
        </div>
      </div>
    </div>
  );
}

function TimelineItem({ event }) {
  const when = new Date(event.date).toLocaleString('en-US', {
    month: 'short', day: 'numeric', hour: 'numeric', minute: '2-digit',
  });

  return (
    <div className="flex gap-3">
      <div className="flex flex-col items-center">
        <div className="w-2 h-2 rounded-full bg-blue-500 mt-1.5" />
        <div className="w-px flex-1 bg-gray-200 mt-1" />
      </div>
      <div className="flex-1 pb-3">
        <div className="flex items-baseline gap-2">
          {event.new_status && <StatusBadge status={event.new_status} />}
          <span className="text-xs text-gray-400">{when}</span>
        </div>
        {event.note && <p className="text-sm text-gray-700 mt-1">{event.note}</p>}
      </div>
    </div>
  );
}
