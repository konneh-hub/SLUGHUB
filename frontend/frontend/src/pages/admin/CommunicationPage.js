/**
 * Communication Page - University Admin
 * Manages notifications and communications
 */

import React from 'react';
import MainLayout from '../../layouts/MainLayout';
import { useFetch } from '../../hooks';
import { LoadingSpinner, ErrorAlert, DataTable } from '../../components';
import '../../styles/pages.css';

export const CommunicationPage = () => {
  const { data: notifications, loading, error } = useFetch('/notifications/');

  const notificationColumns = [
    { key: 'title', header: 'Title' },
    { key: 'notification_type', header: 'Type' },
    { key: 'user', header: 'User' },
    { key: 'is_read', header: 'Read', render: (value) => value ? 'Yes' : 'No' },
    { key: 'created_date', header: 'Created Date' },
  ];

  return (
    <MainLayout>
      <div className="page-container">
        <div className="page-header">
          <h1>Communication Center</h1>
        </div>

        <div className="data-section">
          <h2>Notifications</h2>
          {error && <ErrorAlert message={error} />}
          {loading ? (
            <LoadingSpinner />
          ) : (
            <DataTable
              data={notifications?.results || []}
              columns={notificationColumns}
              emptyMessage="No notifications found"
            />
          )}
        </div>
      </div>
    </MainLayout>
  );
};

export default CommunicationPage;