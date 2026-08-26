import React,  { useEffect, useRef } from 'react';

// This component is responsible for rendering the settings popup
export default function SettingsPopup({ onClose, onDeleteAccount, onLogout, onDeleteAllChats }) {
  const popupRef = useRef(null);
 
  useEffect(() => {
    const handleClickOutside = (event) => {
      if (popupRef.current && !popupRef.current.contains(event.target)) {
        onClose(); 
      }
    };

    document.addEventListener('mousedown', handleClickOutside);
    return () => {
      document.removeEventListener('mousedown', handleClickOutside);
    };
  }, [onClose]);

  // This function handles the keydown event for the Escape key
  return (
    <div className="fixed inset-0 z-50">
      <div
        ref={popupRef}
        className="absolute top-15 right-9 bg-white rounded-2xl shadow-lg w-60 p-6"
      >
        <div className="flex flex-col space-y-2 mt-2">
          <button
            type="button"
            className="text-white text-left px-2 py-1 hover:bg-yellow-100 rounded"
            onClick={onDeleteAllChats}
          >
            Delete All Chats
          </button>
          <button
            type="button"
            className="text-white text-left px-2 py-1 hover:bg-yellow-100 rounded"
            onClick={onDeleteAccount}
          >
            Delete Account
          </button>
          <button
            type="button"
            className="text-white text-left px-2 py-1 hover:bg-yellow-100 rounded"
            onClick={onLogout}
          >
            Log out
          </button>
        </div>
      </div>
    </div>
  );
}
