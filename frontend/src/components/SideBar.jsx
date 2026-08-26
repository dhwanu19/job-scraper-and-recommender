import React, { useState, useEffect } from 'react';
import { useNavigate, Link } from 'react-router-dom';
import ErrorModal from './ErrorModal';
import Box from '@mui/material/Box';
import Drawer from '@mui/material/Drawer';
import List from '@mui/material/List';
import Divider from '@mui/material/Divider';
import ListItem from '@mui/material/ListItem';
import ListItemButton from '@mui/material/ListItemButton';
import ListItemText from '@mui/material/ListItemText';
import Button from '@mui/material/Button';
import ChatIcon from '@mui/icons-material/Chat';
import MoreVertIcon from '@mui/icons-material/MoreVert';
import IconButton from '@mui/material/IconButton';
import EditChatForm from './EditChatForm';
import { getChatMetadata, getChatDetails, updateChatMetadata } from '../services/apiService';

// This component is responsible for rendering the sidebar with chat metadata and edit functionality
const SideBar = ({ open, onToggle, onSendUpdatedMessage, refreshTrigger }) => {
  const navigate = useNavigate();
  const [showEditChatForm, setShowEditChatForm] = useState(false);
  const [editChatData, setEditChatData] = useState(null);
  const [detailedChatData, setDetailedChatData] = useState(null);
  const [loading, setLoading] = useState(false);
  const [errorMessage, setErrorMessage] = useState(null);
  const [chats, setChats] = useState([]);

  const refreshChats = async () => {
    try {
      setLoading(true);
      const data = await getChatMetadata();
      setChats(data.metadatas.reverse() || []);
      console.log('Refreshed chats:', data);
    } catch (error) {
      console.error('Error refreshing chats:', error);
      window.location.href = '/login';
    } finally {
      setLoading(false);
    }
  };

  // Function to handle chat selection
  const handleChatSelect = (chatId) => {
    navigate(`/chat/${chatId}`);
    onToggle();
  };

  // Function to fetch detailed chat metadata
  const fetchChatMetadata = async (chatId) => {
    setLoading(true);
    try {
      const data = await getChatDetails(chatId);
      console.log("Retrieved detailed chat metadata:", data);
      return data;
    } catch (error) {
      console.error("Error fetching chat metadata:", error);
      return null;
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    refreshChats();
  }, [refreshTrigger]);

  const handleEditClick = async (chat) => {

    onToggle();
    
    setEditChatData(chat);
    const detailedData = await fetchChatMetadata(chat.id);
    if (detailedData) {
      setDetailedChatData(detailedData);
      setShowEditChatForm(true);
    } else {
      setErrorMessage("Error loading chat details! Please try again.");
    }
  };

  // Function to handle form submission
  const handleFormSubmit = async (formData, urlMatch = true) => {
    try {
      const updatedData = await updateChatMetadata(editChatData.id, formData);
      setShowEditChatForm(false);
      await refreshChats();
      if (onSendUpdatedMessage && urlMatch) {
        onSendUpdatedMessage(formData.formattedMessage);
      }
    } catch (error) {
      console.error("Error updating chat:", error);
      setErrorMessage("Error updating chat! Please try again.");
    }
  };

  const onNewChat = () => {
    window.location.href = '/chat';
  };

  const handleChatDeleted = (deletedChatId) => {
    setChats(cs => cs.filter(c => c.id !== deletedChatId));
    setShowEditChatForm(false);
    navigate('/chat');
  };

  const drawerList = (
    <Box
      sx={{ display: 'flex', flexDirection: 'column', height: '100%', width: 250 }}
      role="presentation"
    >
      <Box sx={{ p: 2, display: 'flex', justifyContent: 'flex-start' }}>
        <Button
          variant="contained"
          onClick={(e) => {
            e.stopPropagation();
            onToggle();
          }}
          sx={{
            backgroundColor: '#00362d',
            '&:hover': { backgroundColor: '#04362c' },
          }}
        >
          &#9776;
        </Button>
      </Box>

      <Box sx={{ p: 2 }}>
        <Button
          variant="contained"
          fullWidth
          onClick={(e) => {
            e.stopPropagation();
            onNewChat();
          }}
          sx={{
            backgroundColor: '#00362d',
            '&:hover': { backgroundColor: '#086b2b' },
          }}
        >
          New Chat
        </Button>
      </Box>

      <Divider />

      <Box sx={{ flexGrow: 1, overflow: 'auto' }} className="custom-scrollbar">
        <List>
          {chats.length === 0 ? (
            <ListItem>
              <ListItemText primary="No Chats" />
            </ListItem>
          ) : (
            chats.map((chat) => (
              <ListItem key={chat.id} disablePadding
                secondaryAction={
                  <IconButton
                    edge="end"
                    id="vert-button"
                    onClick={(e) => {
                      e.stopPropagation();
                      handleEditClick(chat);
                    }}
                  >
                    <MoreVertIcon />
                  </IconButton>
                }
              >
                <ListItemButton onClick={() => handleChatSelect(chat.id)}>
                  <ChatIcon sx={{ mr: 2 }} />
                  <ListItemText primary={chat.title} />
                </ListItemButton>
              </ListItem>
            ))
          )}
        </List>
      </Box>
    </Box>
  );

  return (
    <>
      <Drawer variant="persistent" anchor="left" open={open}>
        {drawerList}
      </Drawer>

      {showEditChatForm && detailedChatData && (
        <EditChatForm
          initialData={detailedChatData.user_context || {}}
          chatId={editChatData.id}
          onSubmit={handleFormSubmit}
          onCancel={() => setShowEditChatForm(false)}
          onChatDeleted={handleChatDeleted}
        />
      )}

      {loading && (
        <div className="fixed inset-0 bg-black/30 z-50 flex justify-center items-center">
          <div className="bg-white p-5 rounded-lg shadow">
            <p>Loading...</p>
          </div>
        </div>
      )}
    </>
  );
};

export default SideBar;
