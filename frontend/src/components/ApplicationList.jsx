// The main list view. Each row shows company/role and a dropdown to change status.
// Status changes call the backend; the backend auto-creates timeline events.

import { useState } from 'react';
import { api } from '../api.js';
import { StatusBadge, STATUS_OPTIONS, STATUS_LABELS } from './StatusBadge.jsx';

export function ApplicationList({ applications, onChanged, onSelect }) {
  if (applications.length === 0) {
    return (
      <div className="text-center py-12 bg-white rounded-lg border border-dashed border-gray-300">
        <p className="text-gray-500">No applications yet. Add your first one above.</p>
      </div>
    );
  }

  return (
    <div className="bg-white rounded-lg shadow-sm border border-gray-200 overflow-hidden">
      <table className="w-full">
        <thead className="bg-gray-50 border-b border-gray-200">
          <tr>
            <Th>Company / Role</Th>
            <Th>Status</Th>
            <Th>Location</Th>
            <Th>Applied</Th>
            <Th></Th>
          </tr>
        </thead>
        <tbody className="divide-y divide-gray-100">
          {applications.map((app) => (
            <Row key={app.id} app={app} onChanged={onChanged} onSelect={onSelect} />
          ))}
        </tbody>
      </table>
    </div>
  );
}

function Th({ children }) {
  return (
    <th className="text-left text-xs font-medium text-gray-500 uppercase tracking-wider px-4 py-3">
      {children}
    </th>
  );
}

function Row({ app, onChanged, onSelect }) {
  const [updating, setUpdating] = useState(false);

  const handleStatusChange = async (e) => {
    const newStatus = e.target.value;
    if (newStatus === app.current_status) return;

    setUpdating(true);
    try {
      await api.updateApplication(app.id, { current_status: newStatus });
      onChanged();
    } catch (err) {
      alert(`Failed to update: ${err.message}`);
    } finally {
      setUpdating(false);
    }
  };

  const handleDelete = async (e) => {
    e.stopPropagation();
    if (!confirm(`Delete ${app.company} — ${app.role}?`)) return;
    try {
      await api.deleteApplication(app.id);
      onChanged();
    } catch (err) {
      alert(`Failed to delete: ${err.message}`);
    }
  };

  const dateApplied = new Date(app.date_applied).toLocaleDateString('en-US', {
    month: 'short', day: 'numeric',
  });

  return (
    <tr className="hover:bg-gray-50 cursor-pointer" onClick={() => onSelect(app.id)}>
      <td className="px-4 py-3">
        <div className="font-medium text-gray-900">{app.company}</div>
        <div className="text-sm text-gray-500">{app.role}</div>
      </td>
      <td className="px-4 py-3">
        <div className="flex items-center gap-2" onClick={(e) => e.stopPropagation()}>
          <StatusBadge status={app.current_status} />
          <select
            value={app.current_status}
            onChange={handleStatusChange}
            disabled={updating}
            className="text-xs border border-gray-300 rounded px-1 py-0.5 bg-white"
          >
            {STATUS_OPTIONS.map((s) => (
              <option key={s} value={s}>{STATUS_LABELS[s]}</option>
            ))}
          </select>
        </div>
      </td>
      <td className="px-4 py-3 text-sm text-gray-600">{app.location || '—'}</td>
      <td className="px-4 py-3 text-sm text-gray-600">{dateApplied}</td>
      <td className="px-4 py-3 text-right">
        <button
          onClick={handleDelete}
          className="text-gray-400 hover:text-red-600 text-sm"
          aria-label="Delete application"
        >
          Delete
        </button>
      </td>
    </tr>
  );
}
