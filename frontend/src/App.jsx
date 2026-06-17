// Top-level component. Manages:
// - View tabs (List / Dashboard)
// - List of applications (fetched from backend)
// - Selected application (for the detail panel)
// - Status filter

import { useEffect, useState } from 'react';
import { api } from './api.js';
import { ApplicationList } from './components/ApplicationList.jsx';
import { ApplicationForm } from './components/ApplicationForm.jsx';
import { ApplicationDetail } from './components/ApplicationDetail.jsx';
import { Dashboard } from './components/Dashboard.jsx';
import { STATUS_OPTIONS, STATUS_LABELS } from './components/StatusBadge.jsx';

export default function App() {
  const [view, setView] = useState('list');   // 'list' or 'dashboard'
  const [applications, setApplications] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [statusFilter, setStatusFilter] = useState('');
  const [selectedId, setSelectedId] = useState(null);

  // Bumping this counter forces the Dashboard to refetch when data changes.
  const [dashboardKey, setDashboardKey] = useState(0);

  const loadApplications = async () => {
    try {
      const data = await api.listApplications(statusFilter || undefined);
      setApplications(data);
      setDashboardKey((k) => k + 1);
      setError(null);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadApplications();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [statusFilter]);

  return (
    <div className="min-h-screen bg-gray-50">
      <header className="bg-white border-b border-gray-200">
        <div className="max-w-6xl mx-auto px-4 py-4 flex items-center justify-between">
          <div className="flex items-center gap-6">
            <h1 className="text-xl font-bold text-gray-900">Job Application Tracker</h1>
            <nav className="flex gap-1">
              <TabButton active={view === 'list'}      onClick={() => setView('list')}>List</TabButton>
              <TabButton active={view === 'dashboard'} onClick={() => setView('dashboard')}>Dashboard</TabButton>
            </nav>
          </div>
          <span className="text-sm text-gray-500">
            {applications.length} application{applications.length === 1 ? '' : 's'}
          </span>
        </div>
      </header>

      <main className="max-w-6xl mx-auto px-4 py-6">
        {error && (
          <div className="mb-4 p-3 bg-red-50 border border-red-200 rounded text-sm text-red-700">
            <strong>Error:</strong> {error}
            <div className="mt-1 text-xs">Check that the backend is running at http://localhost:8000.</div>
          </div>
        )}

        {view === 'dashboard' ? (
          <Dashboard key={dashboardKey} />
        ) : (
          <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
            {/* Left — list */}
            <div className="lg:col-span-2 space-y-4">
              <ApplicationForm onCreated={loadApplications} />

              <div className="flex items-center gap-2 text-sm">
                <label className="font-medium text-gray-700">Filter:</label>
                <select
                  value={statusFilter}
                  onChange={(e) => setStatusFilter(e.target.value)}
                  className="border border-gray-300 rounded px-2 py-1 bg-white"
                >
                  <option value="">All</option>
                  {STATUS_OPTIONS.map((s) => (
                    <option key={s} value={s}>{STATUS_LABELS[s]}</option>
                  ))}
                </select>
              </div>

              {loading ? (
                <div className="text-center py-12 text-gray-500">Loading...</div>
              ) : (
                <ApplicationList
                  applications={applications}
                  onChanged={loadApplications}
                  onSelect={setSelectedId}
                />
              )}
            </div>

            {/* Right — detail */}
            <div className="lg:col-span-1">
              {selectedId ? (
                <ApplicationDetail
                  applicationId={selectedId}
                  onClose={() => setSelectedId(null)}
                  onChanged={loadApplications}
                />
              ) : (
                <div className="bg-white p-6 rounded-lg border border-dashed border-gray-300 text-center text-sm text-gray-500">
                  Click an application to see its timeline.
                </div>
              )}
            </div>
          </div>
        )}
      </main>
    </div>
  );
}

function TabButton({ active, onClick, children }) {
  return (
    <button
      onClick={onClick}
      className={`text-sm font-medium px-3 py-1 rounded-md transition-colors ${
        active
          ? 'bg-gray-900 text-white'
          : 'text-gray-600 hover:text-gray-900 hover:bg-gray-100'
      }`}
    >
      {children}
    </button>
  );
}
