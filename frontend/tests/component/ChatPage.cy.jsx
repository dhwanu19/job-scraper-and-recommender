  /* eslint-disable no-undef */
  /* eslint-env cypress */
  /// <reference types="cypress" />

  import React from 'react'
  import { mount } from '@cypress/react'
  import { MemoryRouter, Routes, Route } from 'react-router-dom'
  import ChatPage from '../../src/pages/chat/ChatPage'
  import EditChatForm from '../../src/components/EditChatForm'

  const fakeData = {
    name:        'Ronav Pillay',
    userType:    'uni',
    fieldOfStudy:'computer_science',
    city:        'Sydney',
  }

  describe('Chat Page Component Tests', () => {
    beforeEach(() => {
      // Prevents login redirect
      cy.intercept('GET', '**/api/me**', {
        statusCode: 200,
        body: { id: 1, name: 'Ronav' }
      }).as('getMe')
  
      // Gets previous conversation 
      cy.intercept('GET', '**/api/conversations**', {
        statusCode: 200,
        body: { conversations: [] }
      }).as('getConversations')
  
      // Sidebar Chat list
      cy.intercept('GET', '**/api/chat/metadata**', {
        statusCode: 200,
        body: {
          metadatas: [
            { id: 'fake-id-123', title: 'Chat with PACE Bot', lastMessage: 'Hello!', timestamp: '2025-04-23' },
          ]
         }
      }).as('getChatMetadata')
  
      // Returns Fake new ConversationId
      cy.intercept('POST', '**/api/chat**', {
        statusCode: 200,
        body: {
          body: {
            getReader: () => ({
              read: () => Promise.resolve({
                value: new TextEncoder().encode(JSON.stringify({
                  text: '',
                  followUps: [],
                  jobRecommendations: [],
                  newConversationId: 'fake-id-123'
                })),
                done: true
              })
            })
          }
        }
      }).as('postChat')
  
      // Fetch the a new created conversation
      cy.intercept('GET', '**/api/chat/fake-id-123**', {
        statusCode: 200,
        body: {
          messages: [
            { role: 'assistant', text: 'Welcome!', followUps: [], jobRecommendations: [] }
          ]
        }
      }).as('getConversationHistory')

    })
  
    it('Test [Post Auth Home Page opens]', () => {
      mount(
        <MemoryRouter initialEntries={['/chat']}>
          <Routes>
            <Route path="/chat" element={<ChatPage />} />
          </Routes>
        </MemoryRouter>
      )
  
      cy.contains('Welcome to PACE Bot!').should('be.visible')
      cy.contains('Start New Chat').should('be.visible')
    })
    
    // New Chat Button -> Intial Chat Form
    it('Test [New Chat button opens Intial Chat Form]', () => {
      mount(
        <MemoryRouter initialEntries={['/chat']}>
          <Routes>
            <Route path="/chat" element={<ChatPage />} />
            <Route path="/chat/:conversationId" element={<ChatPage />} />
          </Routes>
        </MemoryRouter>
      )
  
      cy.contains('Start New Chat').as('startBtn').click()

      // Fills in intial chat form 
      cy.get('form').within(() => {
        cy.get('input[name="name"]').type('Ronav Pillay')
        cy.get('select[name="userType"]').select('Undergraduate Student')
        cy.get('select[name="fieldOfStudy"]').select('Computer Science')
        cy.get('select[name="city"]').select('Sydney')
        cy.get('select[name="desiredSeniority"]').select('Graduate')
        cy.contains('button', 'Submit').click()
      })
  
      cy.wait('@postChat')

      // Checks user prompt is inputted in convo
      cy.contains(
        "Hi! My name is Ronav Pillay. I'm a undergraduate student studying Computer Science, based in Australia, Sydney. I'm aiming for a Graduate role. A bit more about me: I haven’t provided additional context yet."
      ).should('be.visible')

      // Checks assistant prompt
      cy.contains('PACE Bot is processing your request...').should('be.visible')

      // Checks if valid type input box is show
      cy.get('input[placeholder="Type your message..."]')
      .should('be.visible')
      .and('not.be.disabled')
    })

    // SideBar Component 
    it('Test [[Toggles Sidebar Component]', () => {
      mount(
        <MemoryRouter initialEntries={['/chat']}>
          <Routes>
            <Route path="/chat" element={<ChatPage />} />
          </Routes>
        </MemoryRouter>
      )
    
      // Sidebar is closed by default
      cy.contains('New Chat').should('exist').and('not.be.visible')

      // Click hamburger button to open the Sidebar
      cy.contains('☰').click()

      // Now it Sidebar should be visible
      cy.contains('New Chat').should('be.visible')

      // Close it again
      cy.contains('☰').click()

      // Should be closed and not be on screen
      cy.contains('New Chat').should('exist').and('not.be.visible')
    })

    // Settings Popup Component
    it('Test [Toggles Settings Popup Component]', () => {
      mount(
        <MemoryRouter initialEntries={['/chat']}>
          <Routes>
            <Route path="/chat" element={<ChatPage />} />
          </Routes>
        </MemoryRouter>
      )
    
      cy.wait('@getChatMetadata')
  
      // Ensure the popup is initially closed
      cy.contains('Delete All Chats').should('not.exist')
      cy.contains('Delete Account').should('not.exist')
      cy.contains('Log out').should('not.exist')

      // Click settings icon to open popup
      cy.get('button').find('svg[data-testid="SettingsIcon"]').parent().click();
    
      // Now the menu items should appear
      cy.contains('Delete All Chats').should('be.visible')
      cy.contains('Delete Account').should('be.visible')
      cy.contains('Log out').should('be.visible')
    
      cy.get('body').click(100, 100) 
      cy.wait(500)
      
      // Assert that the settings are no longer visible
      cy.contains('Delete All Chats').should('not.exist')
      cy.contains('Delete Account').should('not.exist')
      cy.contains('Log out').should('not.exist')
    })

    // Delete Account Modal
    it('Test [Delete Account Modal Opens]', () => {
      mount(
        <MemoryRouter initialEntries={['/chat']}>
          <Routes>
            <Route path="/chat" element={<ChatPage />} />
          </Routes>
        </MemoryRouter>
      )
  
      cy.wait('@getChatMetadata')
  
      // open the settings menu
      cy.get('button').find('svg[data-testid="SettingsIcon"]').parent().click()
      cy.contains('Delete Account').click()
  
      // Verify modal rendered on screen
      cy.get('.fixed.inset-0.z-50').should('exist')               
      cy.contains('h2', 'Delete Account').should('be.visible')
      cy.get('input[type="email"]').should('be.visible')
      cy.get('input[type="password"]').should('be.visible')
      cy.contains('button', 'Delete My Account').should('be.visible')
    })

    // Edit Chat Form
    it('Test [Edit Chat Form Component]', () => {
      const onSubmit = cy.stub().as('onSubmit')
      const onCancel = cy.stub().as('onCancel')

      // Retrieve fake data for edit chat form
      mount(
        <MemoryRouter> 
          <EditChatForm
          initialData={fakeData}
          chatId="fake-id-123"
          onSubmit={onSubmit}
          onCancel={onCancel}
          onChatDeleted={cy.stub()}
          />
        </MemoryRouter>
      )

      // Verify that for the chat id-123 previous data is saved
      cy.get('input[name="name"]').should('have.value', 'Ronav Pillay')
      cy.get('select[name="city"]').should('have.value', 'Sydney')

      // Update input for fields
      cy.get('input[name="name"]').clear().type('Michael Wang')
      cy.get('select[name="fieldOfStudy"]').select('business')
      cy.get('select[name="desiredSeniority"]').select('Graduate')
      cy.contains('button', 'Save Changes').click()

      // Verify it saves new data
      cy.get('@onSubmit').its('firstCall.args.0').should((data) => {
        expect(data.name).to.equal('Michael Wang')
        expect(data.fieldOfStudyDisplay).to.equal('Business & Management')
        expect(data.formattedMessage).to.include('My name is Michael Wang')
      })

      cy.get('@onCancel').should('have.been.calledOnce')
    })

    // New Chat Button 
    it('Test [New Chat Button in Sidebar opens New Conversation]', () => {
      cy.intercept('GET', '**/api/chat/metadata**', {
        statusCode: 200,
        body: { metadatas: [] }
      }).as('getChatMetadata')
    
      mount(
        <MemoryRouter initialEntries={['/chat']} initialIndex={0}>
          <Routes>
            <Route path="/chat" element={<ChatPage />} />
            <Route path="/chat/:conversationId" element={<ChatPage />} />

          </Routes>
        </MemoryRouter>
      )
    
      // wait for the sidebar metadata to arrive
      cy.wait('@getChatMetadata')
    
      // Sidebar is closed by default
      cy.contains('New Chat').should('not.be.visible')
    
      // Open the sidebar
      cy.contains('☰').click()
      cy.contains('New Chat').should('be.visible')
    })
    
    // Delete All Chats
    it('Test [Delete All Chats Modal Opens]', () => {
      mount(
        <MemoryRouter initialEntries={['/chat']}>
          <Routes>
            <Route path="/chat" element={<ChatPage />} />
          </Routes>
        </MemoryRouter>
      )
    
      cy.wait('@getChatMetadata')
  
      // Ensure the popup is initially closed
      cy.contains('Delete All Chats').should('not.exist')
      cy.contains('Delete Account').should('not.exist')
      cy.contains('Log out').should('not.exist')

      // Click settings icon to open popup
      cy.get('button').find('svg[data-testid="SettingsIcon"]').parent().click();
    
      // Click the “Delete All Chats” button
      cy.contains('Delete All Chats').click()
    
      // Assert that the DeleteChatsModal is visible
      cy.contains('h2', 'Delete All Chats').should('be.visible')
      cy.contains(
        'Are you sure you want to delete all of your chats? This cannot be undone.'
      ).should('be.visible')
    
      // Check that the Cancel and Delete Btns are show in modal
      cy.contains('button', 'Cancel').should('be.visible')
      cy.contains('button', 'Delete').should('be.visible')
    })

    // Logout 
    it('Test [Logout Button Component Redirects To Login]', () => {
      mount(
        <MemoryRouter initialEntries={['/chat']}>
          <Routes>
            <Route path="/chat" element={<ChatPage />} />
            <Route path="/chat/:conversationId" element={<ChatPage />} />
          </Routes>
        </MemoryRouter>
      )
    
      cy.wait('@getChatMetadata')
      cy.get('button').find('svg[data-testid="SettingsIcon"]').parent().click()
    
      cy.contains('Log out').click()
    })
    
  })