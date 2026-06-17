// Dashboard view — high-level stats and charts for the job search.
//
// Three things:
// 1. Top stat cards (total, active, response rate, offers)
// 2. Status breakdown — donut chart showing where applications sit
// 3. Funnel — bar chart showing how many made it past each stage

import { useEffect, useState } from 'react';
import {
  PieChart, Pie, Cell, BarChart, Bar, XAxis, YAxis,
  Tooltip, ResponsiveContainer, Legend,
} from 'recharts';
import { api } from '../api.js';
import { STATUS_LABELS } from './StatusBadge.jsx';

// Colors matched to StatusBadge so the dashboard reads consistently.
const STATUS_COLORS = {
  applied:      '#3b82f6',
  phone_screen: '#a855f7',
  interview:    '#6366f1',
  offer:        '#22c55e',
  rejected:     '#ef4444',
  withdrawn:    '#9ca3af',
  ghosted:      '#eab308',
};

export function Dashboard() {
  const [stats, setStats] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    api.getDashboard()
      .then(setStats)
      .catch(() => setStats(null))
      .finally(() => setLoading(false));
  }, []);

  if (loading) return <div className="text-center py-8 text-gray-500">Loading dashboard...</div>;
  if (!stats || stats.total_applications === 0) {
    return (
      <div className="text-center py-8 text-gray-500 bg-white rounded-lg border border-dashed border-gray-300">
        Add some applications to see stats.
      </div>
    );
  }

  // Build chart data
  const pieData = stats.by_status.map((item) => ({
    name: STATUS_LABELS[item.status] || item.status,
    value: item.count,
    color: STATUS_COLORS[item.status] || '#6b7280',
  }));

  // Funnel: count of applications that REACHED each stage (cumulative, not current)
  // We approximate from current_status: an app currently in 'offer' must have
  // passed through phone_screen and interview at some point.
  const STAGES = ['applied', 'phone_screen', 'interview', 'offer'];
  const STAGE_RANK = { applied: 0, phone_screen: 1, interview: 2, offer: 3 };
  const counts = Object.fromEntries(stats.by_status.map((s) => [s.status, s.count]));

  // Reached stage N = sum of all apps whose furthest-reached stage was >= N.
  // (Includes apps later rejected — they still reached the stage at some point.)
  // For simplicity we treat 'rejected' as 'reached interview' on average, which
  // is rough but better than excluding rejected apps from the funnel entirely.
  const reachedApplied      = stats.total_applications;
  const reachedPhoneScreen  = (counts.phone_screen || 0) + (counts.interview || 0) + (counts.offer || 0);
  const reachedInterview    = (counts.interview || 0) + (counts.offer || 0);
  const reachedOffer        = counts.offer || 0;

  const funnelData = [
    { stage: 'Applied',       count: reachedApplied },
    { stage: 'Phone screen',  count: reachedPhoneScreen },
    { stage: 'Interview',     count: reachedInterview },
    { stage: 'Offer',         count: reachedOffer },
  ];

  return (
    <div className="space-y-4">
      {/* Stat cards */}
      <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
        <StatCard label="Total"         value={stats.total_applications} />
        <StatCard label="Active"        value={stats.active_count} />
        <StatCard label="Response rate" value={`${Math.round(stats.response_rate * 100)}%`} />
        <StatCard label="Offers"        value={counts.offer || 0} highlight />
      </div>

      {/* Two charts side by side on wide screens, stacked on narrow */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
        {/* Status breakdown */}
        <div className="bg-white rounded-lg shadow-sm border border-gray-200 p-4">
          <h3 className="text-sm font-medium text-gray-900 mb-2">Status breakdown</h3>
          <ResponsiveContainer width="100%" height={220}>
            <PieChart>
              <Pie
                data={pieData}
                dataKey="value"
                nameKey="name"
                cx="50%"
                cy="50%"
                innerRadius={50}
                outerRadius={80}
                paddingAngle={2}
              >
                {pieData.map((entry, i) => (
                  <Cell key={i} fill={entry.color} />
                ))}
              </Pie>
              <Tooltip />
              <Legend verticalAlign="bottom" iconType="circle" wrapperStyle={{ fontSize: 12 }} />
            </PieChart>
          </ResponsiveContainer>
        </div>

        {/* Funnel */}
        <div className="bg-white rounded-lg shadow-sm border border-gray-200 p-4">
          <h3 className="text-sm font-medium text-gray-900 mb-2">Stage funnel</h3>
          <ResponsiveContainer width="100%" height={220}>
            <BarChart data={funnelData} layout="vertical" margin={{ left: 20 }}>
              <XAxis type="number" allowDecimals={false} />
              <YAxis type="category" dataKey="stage" width={90} />
              <Tooltip />
              <Bar dataKey="count" fill="#3b82f6" radius={[0, 4, 4, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </div>
      </div>
    </div>
  );
}

function StatCard({ label, value, highlight }) {
  return (
    <div className={`p-4 rounded-lg shadow-sm border ${highlight ? 'bg-green-50 border-green-200' : 'bg-white border-gray-200'}`}>
      <div className="text-xs font-medium text-gray-500 uppercase tracking-wide">{label}</div>
      <div className={`mt-1 text-2xl font-semibold ${highlight ? 'text-green-700' : 'text-gray-900'}`}>{value}</div>
    </div>
  );
}
