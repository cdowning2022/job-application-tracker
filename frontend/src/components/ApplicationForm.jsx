// Form for adding a new application.
// Lives in a collapsible panel so it doesn't clutter the page when not in use.

import { useState } from 'react';
import { api } from '../api.js';

const EMPTY_FORM = {
  company: '',
  role: '',
  location: '',
  url: '',
  salary_range: '',
  notes: '',
};

export function ApplicationForm({ onCreated }) {
  const [open, setOpen] = useState(false);
  const [form, setForm] = useState(EMPTY_FORM);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState(null);

  const handleChange = (field) => (e) => {
    setForm({ ...form, [field]: e.target.value });
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError(null);

    if (!form.company.trim() || !form.role.trim()) {
      setError('Company and role are required.');
      return;
    }

    setSubmitting(true);
    try {
      // Strip empty optional fields so backend defaults take over
      const payload = Object.fromEntries(
        Object.entries(form).filter(([_, v]) => v.trim() !== '')
      );
      await api.createApplication(payload);
      setForm(EMPTY_FORM);
      setOpen(false);
      onCreated();
    } catch (err) {
      setError(err.message);
    } finally {
      setSubmitting(false);
    }
  };

  if (!open) {
    return (
      <button
        onClick={() => setOpen(true)}
        className="w-full bg-blue-600 hover:bg-blue-700 text-white font-medium py-3 px-4 rounded-lg shadow-sm transition-colors"
      >
        + Add Application
      </button>
    );
  }

  return (
    <div className="bg-white p-6 rounded-lg shadow-sm border border-gray-200">
      <div className="flex justify-between items-center mb-4">
        <h2 className="text-lg font-semibold text-gray-900">Add Application</h2>
        <button
          onClick={() => { setOpen(false); setError(null); }}
          className="text-gray-400 hover:text-gray-600 text-2xl leading-none"
        >
          ×
        </button>
      </div>

      <div className="space-y-3">
        <Input label="Company *"  value={form.company}      onChange={handleChange('company')} />
        <Input label="Role *"     value={form.role}         onChange={handleChange('role')} />
        <Input label="Location"   value={form.location}     onChange={handleChange('location')} />
        <Input label="URL"        value={form.url}          onChange={handleChange('url')} type="url" />
        <Input label="Salary"     value={form.salary_range} onChange={handleChange('salary_range')} placeholder="$50/hr or $100k" />
        <div>
          <label className="block text-sm font-medium text-gray-700 mb-1">Notes</label>
          <textarea
            value={form.notes}
            onChange={handleChange('notes')}
            rows={3}
            className="w-full px-3 py-2 border border-gray-300 rounded-md text-sm focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-transparent"
            placeholder="Anything worth remembering..."
          />
        </div>

        {error && (
          <div className="text-sm text-red-600 bg-red-50 p-2 rounded">{error}</div>
        )}

        <button
          onClick={handleSubmit}
          disabled={submitting}
          className="w-full bg-blue-600 hover:bg-blue-700 disabled:bg-gray-400 text-white font-medium py-2 px-4 rounded-md transition-colors"
        >
          {submitting ? 'Saving...' : 'Save Application'}
        </button>
      </div>
    </div>
  );
}

function Input({ label, value, onChange, type = 'text', placeholder = '' }) {
  return (
    <div>
      <label className="block text-sm font-medium text-gray-700 mb-1">{label}</label>
      <input
        type={type}
        value={value}
        onChange={onChange}
        placeholder={placeholder}
        className="w-full px-3 py-2 border border-gray-300 rounded-md text-sm focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-transparent"
      />
    </div>
  );
}
