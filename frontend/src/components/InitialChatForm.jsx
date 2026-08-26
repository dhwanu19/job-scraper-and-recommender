import React, { useState, useEffect } from 'react';
import { Country, State, City } from 'country-state-city';
import { USER_TYPES, STUDY_FIELDS, CAREER_FIELDS, studyFieldOptions, careerFieldOptions } from '../utils/formMappings';


const InitialChatForm = ({ onSubmit, onCancel }) => {
  const [formData, setFormData] = useState({
    name: '',
    userType: '',
    otherUserType: '',
    fieldOfStudy: '',
    otherFieldOfStudy: '',
    currentField: '',
    otherCurrentField: '',
    experience: '',
    interests: '',
    desiredSeniority: '',
    context: '',
    country: 'AU',
    state: '',
    city: ''
  });

  const [countries, setCountries] = useState([]);
  const [states, setStates] = useState([]);
  const [cities, setCities] = useState([]);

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

  useEffect(() => {
    setCountries(Country.getAllCountries());
  }, []);

  useEffect(() => {
    if (formData.country) {
      setStates(State.getStatesOfCountry(formData.country));
      setFormData(prev => ({ ...prev, state: '', city: '' }));
    } else {
      setStates([]);
    }
  }, [formData.country]);

  useEffect(() => {
    if (formData.country && formData.state) {
      setCities(City.getCitiesOfState(formData.country, formData.state));
      setFormData(prev => ({ ...prev, city: '' }));
    } else {
      setCities([]);
    }
  }, [formData.state, formData.country]);

  useEffect(() => {
    const educationUserTypes = ['uni', 'postgrad', 'research'];
    setShowFieldOfStudy(educationUserTypes.includes(formData.userType));
    setShowOtherUserType(formData.userType === 'other');
    setShowCurrentField(formData.userType === 'career');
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

    formattedData.formattedMessage = `
Hi! My name is ${formData.name}. I'm a ${formattedData.userTypeDisplay.toLowerCase()}${formattedData.fieldOfStudyDisplay ? ` studying ${formattedData.fieldOfStudyDisplay}` : ''}${formattedData.currentFieldDisplay ? `, currently working in ${formattedData.currentFieldDisplay}` : ''}${locationDisplay ? `, based in ${locationDisplay}` : ''}.

${formData.experience ? `I have experience in: ${formData.experience}.` : ''}
${formData.interests ? `My interests include: ${formData.interests}.` : ''}
${formData.desiredSeniority ? `I'm aiming for a ${formData.desiredSeniority} role.` : ''}
A bit more about me: ${formData.context || 'I haven’t provided additional context yet.'}
    `.trim();

    return formattedData;
  };

  const handleSubmit = (e) => {
    e.preventDefault();
    const formattedData = formatFormData();
    onSubmit(formattedData);
  };

  return (
    <div className="fixed inset-0 bg-black/30 z-50 flex justify-center items-center" onClick={onCancel}>
      <div className="bg-white w-full max-w-md max-h-[90vh] overflow-y-auto rounded-2xl shadow-lg p-8 custom-scroll" onClick={(e) => e.stopPropagation()}>
        <h2 className="text-xl font-semibold mb-4">Tell us about yourself</h2>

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
                  <option key={field.value} value={field.value}>{field.label}</option>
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
                  <option key={field.value} value={field.value}>{field.label}</option>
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

          {['career', 'uni', 'postgrad', 'research'].includes(formData.userType) && (
            <div>
              <label className="block font-medium mb-1 text-left">Desired Job Seniority</label>
              <select
                name="desiredSeniority"
                value={formData.desiredSeniority}
                onChange={handleChange}
                className="w-full border border-gray-300 rounded-lg px-3 py-2"
                required
              >
                <option value="">-- Select --</option>
                {validSeniorities.map((level) => (
                  <option key={level} value={level}>{level}</option>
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

          <div className="text-center">
            <button type="submit" className="bg-blue-600 text-white px-5 py-2 rounded-lg hover:bg-blue-700">
              Submit
            </button>
          </div>
        </form>
      </div>
    </div>
  );
};

export default InitialChatForm;
