/**
 * DataTable Component
 * Displays data in a table format
 */

import React from 'react';
import './DataTable.css';
import './DataTable.css';

export const DataTable = ({
  data,
  columns,
  emptyMessage = 'No data available',
  selectable = false,
  selectedItems = [],
  onSelectItem,
  actions = []
}) => {
  if (!data || data.length === 0) {
    return <p className="empty-message">{emptyMessage}</p>;
  }

  return (
    <div className="data-table-container">
      <table className="data-table">
        <thead>
          <tr>
            {selectable && <th />}
            {columns.map((column, index) => (
              <th key={index}>{column.header}</th>
            ))}
            {actions.length > 0 && <th>Actions</th>}
          </tr>
        </thead>
        <tbody>
          {data.map((row, rowIndex) => (
            <tr key={rowIndex}>
              {selectable && (
                <td>
                  <input
                    type="checkbox"
                    checked={selectedItems.includes(row.id)}
                    onChange={() => onSelectItem?.(row.id)}
                  />
                </td>
              )}
              {columns.map((column, colIndex) => (
                <td key={colIndex}>
                  {column.render
                    ? column.render(row[column.key], row)
                    : row[column.key] || '-'
                  }
                </td>
              ))}
              {actions.length > 0 && (
                <td>
                  <div className="action-buttons">
                    {actions.map((action, actionIndex) => (
                      <button
                        key={actionIndex}
                        className="btn btn-secondary"
                        onClick={() => action.action(row)}
                        disabled={action.disabled}
                      >
                        {action.label}
                      </button>
                    ))}
                  </div>
                </td>
              )}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
};

export default DataTable;