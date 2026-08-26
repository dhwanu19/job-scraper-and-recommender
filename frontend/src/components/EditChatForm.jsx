import React, { useState, useEffect } from 'react';
import { USER_TYPES, STUDY_FIELDS, CAREER_FIELDS, studyFieldOptions, careerFieldOptions } from '../utils/formMappings';
import { deleteChat } from '../services/apiService';
import DeleteChatModal from './DeleteChatModal.jsx';
import { useNavigate } from 'react-router-dom';
import ErrorModal from './ErrorModal.jsx';

// This function checks if the current URL matches the target conversation ID
function checkConversationId(targetConvoId) {
  const currentUrl = window.location.href;
  
  const urlParts = currentUrl.split('/');
  const urlConvoId = urlParts[urlParts.length - 1];
  
  const matches = urlConvoId === targetConvoId;
  
  console.log(matches ? true : false);
  
  return matches;
}

// This component is responsible for rendering the edit chat form
const EditChatForm = ({ initialData, onSubmit, onCancel, chatId, onChatDeleted, onSuccess }) => {
  const [formData, setFormData] = useState({
    name: initialData?.name || '',
    userType: initialData?.userType || '',
    otherUserType: initialData?.otherUserType || '',
    fieldOfStudy: initialData?.fieldOfStudy || '',
    otherFieldOfStudy: initialData?.otherFieldOfStudy || '',
    currentField: initialData?.currentField || '',
    otherCurrentField: initialData?.otherCurrentField || '',
    experience: initialData?.experience || '',
    interests: initialData?.interests || '',
    context: initialData?.context || '',
    desiredSeniority: initialData?.desiredSeniority || '',
    country: 'AU',  
    state: '',      
    city: initialData?.city || ''
  });
  
  const cityOptions = [
    "Sydney",
    "Melbourne",
    "Brisbane",
    "Perth",
    "Adelaide",
    "Canberra",
    "Hobart"
  ];
  const validSeniorities = ['Graduate', 'Junior', 'Mid-Level', 'Senior'];
  
  const [showFieldOfStudy, setShowFieldOfStudy] = useState(false);
  const [showOtherUserType, setShowOtherUserType] = useState(false);
  const [showOtherFieldOfStudy, setShowOtherFieldOfStudy] = useState(false);
  const [showCurrentField, setShowCurrentField] = useState(false);
  const [showOtherCurrentField, setShowOtherCurrentField] = useState(false);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [isDeleting, setIsDeleting] = useState(false);
  const [showDesiredSeniority, setShowDesiredSeniority] = useState(false);

  const navigate = useNavigate();
  const [showDeleteModal, setShowDeleteModal] = useState(false);
  const [errorMessage, setErrorMessage] = useState(null);
  
  useEffect(() => {
    if (chatId) {
      const urlMatches = checkConversationId(chatId);
      console.log(`URL match check on form open: ${urlMatches}`);
    }
  }, [chatId]);
  
  useEffect(() => {
    const educationUserTypes = ['uni', 'postgrad', 'research'];
    setShowFieldOfStudy(educationUserTypes.includes(formData.userType));
    setShowOtherUserType(formData.userType === 'other');
    setShowCurrentField(formData.userType === 'career');
    setShowDesiredSeniority([...educationUserTypes, 'career'].includes(formData.userType));
  }, [formData.userType]);
  
  useEffect(() => {
    setShowOtherFieldOfStudy(formData.fieldOfStudy === 'other');
  }, [formData.fieldOfStudy]);
  
  useEffect(() => {
    setShowOtherCurrentField(formData.currentField === 'other');
  }, [formData.currentField]);
  
  const handleChange = (e) => {
    const { name, value } = e.target;
    setFormData(prev => ({ ...prev, [name]: value }));
  };
  
  const formatFormData = () => {
    const formattedData = { ...formData };
    
    formattedData.userTypeDisplay = formData.userType === 'other'
      ? formData.otherUserType
      : USER_TYPES[formData.userType] || formData.userType;
    
    if (showFieldOfStudy) {
      formattedData.fieldOfStudyDisplay = formData.fieldOfStudy === 'other'
        ? formData.otherFieldOfStudy
        : STUDY_FIELDS[formData.fieldOfStudy] || formData.fieldOfStudy;
    }
    
    if (showCurrentField) {
      formattedData.currentFieldDisplay = formData.currentField === 'other'
        ? formData.otherCurrentField
        : CAREER_FIELDS[formData.currentField] || formData.currentField;
    }

    const locationDisplay = `Australia${formData.city ? `, ${formData.city}` : ''}`;
    formattedData.locationDisplay = locationDisplay;
    
    let message = `
    Sorry, can I update my info?
  
    My name is ${formData.name}. I'm a ${formattedData.userTypeDisplay.toLowerCase()}`;
    
    if (formattedData.fieldOfStudyDisplay) {
      message += ` studying ${formattedData.fieldOfStudyDisplay}`;
    }
    if (showDesiredSeniority && formattedData.desiredSeniority) {
      message += `\nI'm aiming for a ${formattedData.desiredSeniority} role.`;  
    }
    if (formattedData.currentFieldDisplay) {
      message += `, currently working in ${formattedData.currentFieldDisplay}`;
    }
    if (locationDisplay) {
      message += `, based in ${locationDisplay}`;
    }
    message += `.
    `;
    if (formData.experience) {
      message += `I have experience in: ${formData.experience}.
    `;
    }
    if (formData.interests) {
      message += `My interests include: ${formData.interests}.
    `;
    }
    const contextText = formData.context || "I haven't provided additional context yet.";
    message += `A bit more about me: ${contextText}`;
    
    formattedData.formattedMessage = message.trim();
    
    return formattedData;
  };

  // This function handles the form submission
  const handleSubmit = async (e) => {
    e.preventDefault();
    
    if (isDeleting) return;
    
    setIsSubmitting(true);
    
    const urlMatches = checkConversationId(chatId);
    const formattedData = formatFormData();
    
    try {
      if (urlMatches) {
        console.log("URL matches chat ID, proceeding with form submission");
        await onSubmit(formattedData);
      } else {
        onSubmit(formattedData, urlMatches);
        console.log("URL does not match chat ID, calling API directly");
        const requestBody = {
          "conversation_id": chatId,
          "message": formattedData.formattedMessage
        };

        const response = await fetch('http://localhost:8000/api/chat', {
          method: 'POST',
          headers: {
            'Content-Type': 'application/json',
            'Authorization': `Bearer ${localStorage.getItem('token')}`
          },
          body: JSON.stringify(requestBody)
        });

        if (!response.ok) {
          throw new Error('Failed to save changes');
        }
        
        console.log("Response from API:", response);
      }
      
      onCancel();
      
      if (onSuccess) {
        onSuccess("Profile updated successfully");
      }
    } catch (error) {
      console.error("Error submitting form:", error);
      setErrorMessage("Failed to save changes. Please try again.");
    } finally {
      setIsSubmitting(false);
    }
  };
  
  // This function handles the delete button click
  const handleDeleteClick = (e) => {
    e.preventDefault();
    e.stopPropagation();
    setIsDeleting(true);
    setShowDeleteModal(true);
  };

  // This function handles the delete confirmation
  const handleConfirmDelete = async () => {
    try {
      await deleteChat(chatId);
      setShowDeleteModal(false);
      onChatDeleted(chatId);    
    } catch (err) {
      console.error('Failed to delete chat', err);
      setErrorMessage("Error deleting chat! Please try again.");
      setIsDeleting(false);
    }
  };
  
  // This function handles the cancel delete action
  const handleCancelDelete = () => {
    setShowDeleteModal(false);
    setIsDeleting(false);
  };

  return (
    <div className="fixed inset-0 bg-black/30 z-[1300] flex justify-center items-center" onClick={onCancel}>
      <div className="z-[1305] bg-white w-full max-w-md max-h-[90vh] overflow-y-auto rounded-2xl shadow-lg p-8 custom-scroll relative" onClick={(e) => e.stopPropagation()}>
        
        <h2 className="text-xl font-semibold mb-4">Edit Chat Details</h2>
  
        <form onSubmit={handleSubmit} className="space-y-4">
          <div>
            <label className="block font-medium mb-1 text-left">Name</label>
            <input 
              type="text" 
              name="name" 
              value={formData.name} 
              onChange={handleChange}
              className="w-full border border-gray-300 rounded-lg px-3 py-2 focus:outline-none focus:ring focus:ring-blue-200"
              required
            />
          </div>
  
          <div>
            <label className="block font-medium mb-1 text-left">Current Phase in Life</label>
            <select 
              name="userType" 
              value={formData.userType} 
              onChange={handleChange}
              className="w-full border border-gray-300 rounded-lg px-3 py-2 focus:outline-none focus:ring focus:ring-blue-200"
              required
            >
              <option value="">-- Select --</option>
              <option value="k12">K-12 Student</option>
              <option value="uni">Undergraduate Student</option>
              <option value="postgrad">Postgraduate Student</option>
              <option value="research">Research Student</option>
              <option value="career">Career Changer</option>
              <option value="other">Other</option>
            </select>
          </div>
  
          {showOtherUserType && (
            <div>
              <label className="block font-medium mb-1 text-left">Please specify</label>
              <input 
                type="text" 
                name="otherUserType" 
                value={formData.otherUserType} 
                onChange={handleChange}
                className="w-full border border-gray-300 rounded-lg px-3 py-2"
                required
              />
            </div>
          )}
  
          {showCurrentField && (
            <div>
              <label className="block font-medium mb-1 text-left">Current Field</label>
              <select 
                name="currentField" 
                value={formData.currentField} 
                onChange={handleChange}
                className="w-full border border-gray-300 rounded-lg px-3 py-2"
                required
              >
                <option value="">-- Select --</option>
                {careerFieldOptions.map(field => (
                  <option key={field.value} value={field.value}>
                    {field.label}
                  </option>
                ))}
              </select>
            </div>
          )}
  
          {showOtherCurrentField && (
            <div>
              <label className="block font-medium mb-1">Please specify current field</label>
              <input 
                type="text" 
                name="otherCurrentField" 
                value={formData.otherCurrentField} 
                onChange={handleChange}
                className="w-full border border-gray-300 rounded-lg px-3 py-2"
                required
              />
            </div>
          )}
  
          {showFieldOfStudy && (
            <div>
              <label className="block font-medium mb-1 text-left">Field of Study</label>
              <select 
                name="fieldOfStudy" 
                value={formData.fieldOfStudy} 
                onChange={handleChange}
                className="w-full border border-gray-300 rounded-lg px-3 py-2"
                required
              >
                <option value="">-- Select --</option>
                {studyFieldOptions.map(field => (
                  <option key={field.value} value={field.value}>
                    {field.label}
                  </option>
                ))}
              </select>
            </div>
          )}
  
          {showOtherFieldOfStudy && (
            <div>
              <label className="block font-medium mb-1">Please specify field</label>
              <input 
                type="text" 
                name="otherFieldOfStudy" 
                value={formData.otherFieldOfStudy} 
                onChange={handleChange}
                className="w-full border border-gray-300 rounded-lg px-3 py-2"
                required
              />
            </div>
          )}
  
          <div>
            <label className="block font-medium mb-1 text-left">Country</label>
            <select 
              name="country" 
              value={formData.country} 
              onChange={handleChange}
              className="w-full border border-gray-300 rounded-lg px-3 py-2 bg-gray-100 cursor-not-allowed"
              disabled
            >
              <option value="AU">Australia</option>
            </select>
          </div>
  
          <div>
            <label className="block font-medium mb-1 text-left">City</label>
            <select 
              name="city" 
              value={formData.city} 
              onChange={handleChange}
              className="w-full border border-gray-300 rounded-lg px-3 py-2"
            >
              <option value="">-- Select City --</option>
              {cityOptions.map((city) => (
                <option key={city} value={city}>{city}</option>
              ))}
            </select>
          </div>
  
          <div>
            <label className="block font-medium mb-1 text-left">Experience</label>
            <input
              type="text"
              name="experience"
              value={formData.experience}
              onChange={handleChange}
              className="w-full border border-gray-300 rounded-lg px-3 py-2"
              placeholder="e.g. 2 years in marketing, internships, etc."
            />
          </div>
  
          <div>
            <label className="block font-medium mb-1 text-left">Interests</label>
            <input
              type="text"
              name="interests"
              value={formData.interests}
              onChange={handleChange}
              className="w-full border border-gray-300 rounded-lg px-3 py-2"
              placeholder="e.g. AI, design, education"
            />
          </div>
              
          {showDesiredSeniority && (
            <div>
              <label className="block font-medium mb-1 text-left">
                Desired Job Seniority
              </label>
              <select
                name="desiredSeniority"
                value={formData.desiredSeniority}
                onChange={handleChange}
                className="w-full border border-gray-300 rounded-lg px-3 py-2"
                required
              >
                <option value="">-- Select --</option>
                {validSeniorities.map(level => (
                  <option key={level} value={level}>
                    {level}
                  </option>
                ))}
              </select>
            </div>
          )}
          <div>
            <label className="block font-medium mb-1 text-left">Additional Context</label>
            <textarea 
              name="context" 
              rows="4" 
              value={formData.context} 
              onChange={handleChange}
              className="w-full border border-gray-300 rounded-lg px-3 py-2"
            />
          </div>
  
          <div className="flex justify-between items-center mt-4">
            <button 
              type="submit" 
              className={`bg-blue-600 text-white px-5 py-2 rounded-lg hover:bg-blue-700 ${isSubmitting || isDeleting ? 'opacity-70 cursor-not-allowed' : ''}`}
              disabled={isSubmitting || isDeleting}
            >
              {isSubmitting ? 'Saving...' : 'Save Changes'}
            </button>
            <button
              type="button"
              onClick={handleDeleteClick}
              className="bg-red-600 text-white px-5 py-2 rounded-lg hover:bg-red-700"
              disabled={isSubmitting || isDeleting}
            >
              Delete Chat
            </button>
          </div>
        </form>
        
        {errorMessage && (
          <ErrorModal
            message={errorMessage}
            onClose={() => setErrorMessage(null)}
          />
        )}
        
        {showDeleteModal && (
          <DeleteChatModal
            onClose={handleCancelDelete}
            onConfirm={handleConfirmDelete}
          />
        )}
      </div>
    </div>
  );
};

export default EditChatForm;
