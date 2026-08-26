import React, { useState } from 'react';


// This component is responsible for rendering the delete account modal
const DeleteAccountModal = ({ onClose, onConfirmDelete }) => {
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');

  const handleSubmit = (e) => {
    e.preventDefault();
    onConfirmDelete(email, password);
  };

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center bg-black/50"
      onClick={onClose} // close modal when background is clicked
      data-testid="delete-account-modal"
    >
      <div
        className="bg-white rounded-md p-6 w-full max-w-sm relative"
        onClick={(e) => e.stopPropagation()} // prevent click from propagating to the background
      >
        <h2 className="text-2xl font-bold mb-4">Delete Account</h2>
        <form onSubmit={handleSubmit}>
          <label className="block mb-2">
            <span>Email</span>
            <input
              className="block w-full border rounded px-3 py-2 mt-1"
              type="email"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              required
            />
          </label>

          <label className="block mb-4">
            <span>Password</span>
            <input
              className="block w-full border rounded px-3 py-2 mt-1"
              type="password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              required
            />
          </label>

          <button
            type="submit"
            className="bg-red-600 text-white px-4 py-2 rounded hover:bg-red-700"
          >
            Delete My Account
          </button>
        </form>
      </div>
    </div>
  );
};

export default DeleteAccountModal;
