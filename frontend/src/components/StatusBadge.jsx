// Colored pill component for displaying an application's status.
// One source of truth for status colors across the whole app.

const STATUS_STYLES = {
  applied:      'bg-blue-100 text-blue-800',
  phone_screen: 'bg-purple-100 text-purple-800',
  interview:    'bg-indigo-100 text-indigo-800',
  offer:        'bg-green-100 text-green-800',
  rejected:     'bg-red-100 text-red-800',
  withdrawn:    'bg-gray-200 text-gray-700',
  ghosted:      'bg-yellow-100 text-yellow-800',
};

const STATUS_LABELS = {
  applied:      'Applied',
  phone_screen: 'Phone Screen',
  interview:    'Interview',
  offer:        'Offer',
  rejected:     'Rejected',
  withdrawn:    'Withdrawn',
  ghosted:      'Ghosted',
};

export function StatusBadge({ status }) {
  const style = STATUS_STYLES[status] || 'bg-gray-100 text-gray-800';
  const label = STATUS_LABELS[status] || status;
  return (
    <span className={`inline-block px-2 py-0.5 text-xs font-medium rounded-full ${style}`}>
      {label}
    </span>
  );
}

// Exported constants so other components can use the same status list/labels.
export const STATUS_OPTIONS = Object.keys(STATUS_LABELS);
export { STATUS_LABELS };
