import React, { useState, useEffect } from 'react';
import { useNavigate, useParams } from 'react-router-dom';

// Components
import SideBar from '../../components/SideBar';
import SettingsPopup from '../../components/SettingsPopup'
import InitialChatForm from '../../components/InitialChatForm';
import DeleteAccountModal from '../../components/DeleteAccountModal';
import DeleteAllChatsModal from '../../components/DeleteAllChatsModal';
import ErrorModal from '../../components/ErrorModal';
import TypingText from '../../components/TypingText';

import SettingsIcon from '@mui/icons-material/Settings';

// Sub-components & Utilities
import { processMessage } from './chatUtils';
import ChatHeader from './ChatHeader';
import ChatInput from './ChatInput';
import ChatMessage from './ChatMessage';
import { handleStreamResponse } from '../../utils/streamResponse';
import { getConversationHistory, postChatMessage, deleteAccount, deleteAllChats } from '../../services/apiService';


export default function ChatPage() {
  const navigate = useNavigate();
  const { conversationId } = useParams();

  // State Variables
  const [isSideBarOpen, setIsSideBarOpen] = useState(false);
  const [inputValue, setInputValue] = useState('');
  const [messages, setMessages] = useState([]);
  const [isLoading, setIsLoading] = useState(false);
  const [showInitialForm, setShowInitialForm] = useState(false);
  const [chatInitialized, setChatInitialized] = useState(false);
  const [showJobModal, setShowJobModal] = useState(false);
  const [selectedJob, setSelectedJob] = useState(null);
  const [isSettingsOpen, setIsSettingsOpen] = useState(false);
  const [isDeleteModalOpen, setIsDeleteModalOpen] = useState(false);
  const [refreshTrigger, setRefreshTrigger] = useState(0);
  const [showDeleteAllModal, setShowDeleteAllModal] = useState(false);
  const [errorMessage, setErrorMessage] = useState(null);

  useEffect(() => {
    if (conversationId) {
      setShowInitialForm(false);
    }
  }, [conversationId]);

  // Fetches and loads conversation history when the component mounts or the conversation ID changes
  useEffect(() => {
    const fetchConversationHistory = async () => {
      if (conversationId) {
        try {
          const data = await getConversationHistory(conversationId);
          if (data.messages && Array.isArray(data.messages)) {
            const processedMessages = data.messages.map((msg) => processMessage(msg));
            
            const messagesWithButtons = processedMessages.map((msg, index, array) => {
              if (index !== array.length - 1 && msg.role === 'assistant') {
                return {
                  ...msg,
                  followUps: []
                };
              }
              return msg;
            });
            
            setMessages(messagesWithButtons);
            setChatInitialized(true);
          }
        } catch (error) {
          console.error('Error fetching conversation history:', error);
          navigate('/chat', { replace: true });
        }
      }
    };

    fetchConversationHistory();
  }, [conversationId, navigate]);

  // Toggles the sidebar open/closed
  const handleToggleSideBar = () => {
    setIsSideBarOpen(prevState => !prevState);
  };

  // Handles the input change in the chat input field
  const handleInputChange = (e) => {
    setInputValue(e.target.value);
  };

  // Handles the initial form submission
  const handleInitialFormSubmit = async (formData) => {
    setShowInitialForm(false);
    setChatInitialized(true);

    console.log('Initial form data:', formData);
    await handleConfirmedInput(formData.formattedMessage, formData);
  };

  // Handles the cancel action of the initial form
  const handleInitialFormCancel = () => {
    setShowInitialForm(false);
  };

  // Handles the confirmed input from the user
  const handleConfirmedInput = async (overrideValue = null, formData = null) => {
    const valueToUse = overrideValue || inputValue;
    
    setMessages(prev => {
      const updatedMessages = [...prev];
      if (updatedMessages.length > 0 && updatedMessages[updatedMessages.length - 1].role === 'assistant') {
        updatedMessages[updatedMessages.length - 1] = {
          ...updatedMessages[updatedMessages.length - 1],
          followUps: []
        };
      }
      return updatedMessages;
    });
    
    if (valueToUse.trim() && !isLoading) {
      setMessages(prev => [...prev, { role: 'user', text: valueToUse, followUps: [] }]);
      setInputValue('');
      setIsLoading(true);

      setMessages(prev => [
        ...prev,
        { role: 'assistant', text: 'PACE Bot is processing your request...', followUps: [] }
      ]);

      try {
        const requestBody = {
          message: valueToUse,
          conversation_id: conversationId,
        };
        
        if (formData && !conversationId) {
          requestBody.user_context = formData;
        }
  
        const response = await postChatMessage(requestBody);

        const reader = response.body.getReader();
        await handleStreamResponse(reader, (visibleText, followUpQuestions, jobRecommendations, newConversationId) => {
          if (newConversationId && !conversationId) {
            navigate(`/chat/${newConversationId}`, { replace: true });
          }
          setMessages(prev => {
            const updatedMessages = [...prev];
            const lastMessageIndex = updatedMessages.length - 1;
            const currentJobRecommendations =
              jobRecommendations.length > 0
                ? jobRecommendations
                : (updatedMessages[lastMessageIndex].jobRecommendations || []);
            
            updatedMessages[lastMessageIndex] = {
              role: 'assistant',
              text: visibleText.trim(),
              followUps: followUpQuestions,
              jobRecommendations: currentJobRecommendations,
            };
            
            return updatedMessages;
          });
        });
  
        setIsLoading(false);
        setRefreshTrigger(prev => prev + 1);
      } catch (error) {
        setMessages(prev => {
          const updatedMessages = [...prev];
          updatedMessages.pop();
          return [
            ...updatedMessages,
            { role: 'assistant', text: 'Sorry, there was an error processing your request.', followUps: [], jobRecommendations: [] }
          ];
        });
        setIsLoading(false);
      }
    }
  };

  // Handles the submission of the updated message
  const handleSendUpdatedMessage = async (newPromptMessage) => {
    setMessages(prev => [...prev, { role: 'user', text: newPromptMessage, followUps: [] }]);
    setIsLoading(true);
  
    setMessages(prev => [
      ...prev,
      { role: 'assistant', text: 'PACE Bot is processing your updated settings...', followUps: [] }
    ]);

    const requestBody = {
      message: newPromptMessage,
      conversation_id: conversationId,
    };
  
    try {
      const response = await postChatMessage(requestBody);
      const reader = response.body.getReader();
      await handleStreamResponse(reader, (visibleText, followUpQuestions, jobRecommendations) => {
        setMessages(prev => {
          const updatedMessages = [...prev];
          const lastMessageIndex = updatedMessages.length - 1;
          const currentJobRecommendations =
            jobRecommendations.length > 0
              ? jobRecommendations
              : (updatedMessages[lastMessageIndex].jobRecommendations || []);
          updatedMessages[lastMessageIndex] = {
            role: 'assistant',
            text: visibleText.trim(),
            followUps: followUpQuestions,
            jobRecommendations: currentJobRecommendations,
          };
          return updatedMessages;
        });
      });

      setIsLoading(false);
    } catch (error) {
      setMessages(prev => {
        const updatedMessages = [...prev];
        updatedMessages.pop();
        return [
          ...updatedMessages,
          { role: 'assistant', text: 'Sorry, there was an error processing your updated prompt.', followUps: [], jobRecommendations: [] }
        ];
      });
      setIsLoading(false);
    }
  };

  // Handles the click event for follow-up questions
  const handleFollowUpClick = (question) => {
    setInputValue(question);
    handleConfirmedInput(question);
  };

  // Handles the click event for job recommendations
  const handleJobRecommendationClick = (job) => {
    // setSelectedJob(job);
    // setShowJobModal(true);
    console.log("Job recommendation clicked:", job);
    console.log("url:", job.url);
    window.open(job.url, '_blank');
  };
  
  // Handles the key down event for the input field
  const handleKeyDown = (e) => {
    if (e.key === 'Enter' && !isLoading) {
      handleConfirmedInput();
    }
  };

  // Handles the click event for deleting the account
  const handleDeleteAccount = () => {
    setIsDeleteModalOpen(true);
  };


  // Handles the confirmation of account deletion
  const handleConfirmDeleteAccount = async (email, password) => {
    try {
      await deleteAccount(email, password);
      localStorage.removeItem('token');
      navigate('/login');
    } catch (error) {
      console.error('Error deleting account:', error);
      setErrorMessage("Error deleting account! Please try again");
    } finally {
      setIsDeleteModalOpen(false);
    }
  }

  // Handles the logout action
  const handleLogout = () => {
    localStorage.removeItem('token');
    navigate('/login');
  };

  // Handles the click event for deleting all chats
  const handleDeleteAllChats = () => {
    setShowDeleteAllModal(true);
  };

// called when user confirms in our custom modal
const confirmDeleteAllChats = async () => {
  try {
    await deleteAllChats();
    window.location.reload();
  } catch (err) {
    console.error(err);
    setErrorMessage("Error deleting all chats! Please try again!");
  } finally {
    setShowDeleteAllModal(false);
  }
  };

  
  // Handles the click event for the job modal
  return (
    <div className="fixed inset-0 overflow-hidden flex bg-transparent">
      {showInitialForm && (
        <InitialChatForm 
          onSubmit={handleInitialFormSubmit} 
          onCancel={handleInitialFormCancel} 
        />
      )}

      {!isSideBarOpen && (
        <button
          onClick={handleToggleSideBar}
          className="absolute top-5 left-5 text-2xl focus:outline-none z-50 text-white"
        >
          &#9776;
        </button>
      )}

      <SideBar 
        open={isSideBarOpen} 
        onToggle={handleToggleSideBar} 
        onSendUpdatedMessage={handleSendUpdatedMessage} 
        refreshTrigger={refreshTrigger} 
      />
      
      <div className={`relative flex-1 bg-transparent transition-all duration-300 ${isSideBarOpen ? 'ml-[250px]' : 'ml-0'}`}>
      <button
        data-testid="settings-button"
        onClick={() => setIsSettingsOpen(true)}
        className="absolute top-5 right-5 z-50 w-10 h-10 p-0 bg-transparent rounded-full focus:outline-none hover:ring-2 hover:ring-[#02362d] transition-all"
      >
        <div className="w-full h-full bg-[#01362D] rounded-full flex items-center justify-center">
          <SettingsIcon className="text-white" />
        </div>
      </button>
        
        {messages.length === 0 ? (
          <div className="flex flex-col items-center justify-center h-full">
            <TypingText text="Welcome to PACE Bot!" speed={80} />
            <button
              onClick={() => setShowInitialForm(true)}
              className="mb-8 px-6 py-3 bg-[#02362d] text-white text-lg rounded-lg hover:bg-[#024f36] transition-colors"
            >
              Start New Chat
            </button>
          </div>
        ) : (
          <div className="flex flex-col h-full">
            <ChatHeader 
              conversationId={conversationId} 
              onToggleSettings={() => setIsSettingsOpen(prev => !prev)} 
            />
            
            <main className="flex-1 px-6 py-4 overflow-y-auto">
              <div className="mx-auto max-w-2xl w-full">
                {messages.map((msg, index) => (
                  <ChatMessage
                    key={index}
                    msg={msg}
                    onFollowUpClick={handleFollowUpClick}
                    onJobClick={(selectedJob) => {
                      setSelectedJob(selectedJob);
                      setShowJobModal(true);
                    }}
                  />
                ))}
              </div>
            </main>

            <ChatInput 
              inputValue={inputValue} 
              isLoading={isLoading} 
              onChange={handleInputChange} 
              onKeyDown={handleKeyDown} 
            />
          </div>
        )}
      </div>

      {isDeleteModalOpen && (
        <DeleteAccountModal
          onClose={() => setIsDeleteModalOpen(false)}
          onConfirmDelete={handleConfirmDeleteAccount}
        />
      )}

      {showJobModal && selectedJob && (
        <div className="fixed inset-0 flex items-center justify-center z-50">
          <div
            className="absolute inset-0 bg-black opacity-50"
            onClick={() => setShowJobModal(false)}
          />
          <div className="relative bg-white p-4 rounded shadow-md max-w-md w-full">
            <h2 className="text-xl font-semibold mb-2">{selectedJob.title}</h2>
            <p><strong>Match:</strong> {selectedJob.match}</p>
            <p><strong>Field:</strong> {selectedJob.field}</p>
            <p><strong>Salary:</strong> {selectedJob.salary}</p>
            <p><strong>Summary:</strong> {selectedJob.summary}</p>
            <button
              onClick={() => setShowJobModal(false)}
              className="mt-4 bg-blue-500 text-white px-4 py-2 rounded hover:bg-blue-600 transition-colors"
            >
              Close
            </button>
          </div>
        </div>
      )}

      {showDeleteAllModal && (
        <DeleteAllChatsModal
          onClose={() => setShowDeleteAllModal(false)}
          onConfirm={confirmDeleteAllChats}
        />
      )}
      
      {isSettingsOpen && (
        <SettingsPopup
          onClose={() => setIsSettingsOpen(false)}
          onDeleteAccount={handleDeleteAccount}
          onLogout={handleLogout}
          onDeleteAllChats={handleDeleteAllChats}
        />
      )}

      {errorMessage && (
        <ErrorModal
          message={errorMessage}
          onClose={() => setErrorMessage(null)}
        />
      )}
    </div>
  );
}