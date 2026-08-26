/* eslint-env mocha */
/* global cy, describe, it, beforeEach */

/// <reference types="cypress" />

describe('PACE Bot - Full E2E Tests', () => {

    beforeEach(() => {
        cy.log('hello');

      // Mocks for login and chat
      cy.intercept('GET', '**/api/me**', { statusCode: 200, body: { id: 1, name: 'Ronav' } }).as('getMe')
      cy.intercept('GET', '**/api/conversations**', { statusCode: 200, body: { conversations: [] } }).as('getConversations')
      cy.intercept('GET', '**/api/chat/metadata**', { statusCode: 200, body: { metadatas: [] } }).as('getChatMetadata')

      // Mock POST /api/chat to simulate bot reply with followUps and jobRecommendations
      cy.intercept('POST', '**/api/chat', {
        statusCode: 200,
        body: {
          body: {
            getReader: () => {
              let calls = 0;
              return {
                read: () => {
                    console.log('in read')
                  calls++;
                  if (calls === 1) {
                    console.log('incall 1')

                    return Promise.resolve({
                      value: new TextEncoder().encode('Here are some job suggestions! '),
                      done: false
                    });
                  }
                  if (calls === 2) {
                    console.log('incall 2')
                    return Promise.resolve({
                      value: new TextEncoder().encode(JSON.stringify({
                        followUps: ['Tell me more about internships'],
                        jobRecommendations: [
                          {
                            title: 'Software Engineer at Atlassian',
                            match: '90%',
                            field: 'Software Development',
                            salary: '$120,000',
                            summary: 'Work on cutting-edge software tools.',
                            url: 'https://www.linkedin.com/jobs/view/12345/',
                          }
                        ],
                        newConversationId: 'fake-id-123'
                      })),
                      done: true
                    });
                  }
                  return Promise.resolve({ done: true });
                }
              };
            }
          }
        }
      }).as('postChat')
      
      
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

      // Mock GET chat/fake-id-123
      cy.intercept('GET', '**/api/chat/fake-id-123**', {
        statusCode: 200,
        body: {
          messages: [
            { role: 'assistant', text: 'Welcome!', followUps: [], jobRecommendations: [] }
          ],
        }
      }).as('getConversationHistory')
  
      // Simulate a logged-in user
      cy.window().then((win) => {
        win.localStorage.setItem('token', 'test-token')
      })
  
      cy.visit('/chat')
    })
  
    it('1. Login and Visit Chat Page', () => {
      cy.contains('Welcome to PACE Bot!').should('be.visible')
      cy.contains('Start New Chat').should('be.visible')
    })
  
    // it('2. Start a New Chat', () => {
    //   cy.contains('Start New Chat').click()
  
    //   cy.get('form').within(() => {
    //     cy.get('input[name="name"]').type('Ronav Pillay')
    //     cy.get('select[name="userType"]').select('Undergraduate Student')
    //     cy.get('select[name="fieldOfStudy"]').select('Computer Science')
    //     cy.get('select[name="city"]').select('Sydney')
    //     cy.get('select[name="desiredSeniority"]').select('Graduate')
    //     cy.contains('button', 'Submit').click()
    //   })
  
    //   cy.wait('@postChat')
    //   cy.contains('Here are some job suggestions!').should('be.visible')
    // })
  
    it('3. Send a Message to the Bot', () => {
      cy.contains('Start New Chat').click()
  
      cy.get('form').within(() => {
        cy.get('input[name="name"]').type('Ronav Pillay')
        cy.get('select[name="userType"]').select('Undergraduate Student')
        cy.get('select[name="fieldOfStudy"]').select('Computer Science')
        cy.get('select[name="city"]').select('Sydney')
        cy.get('select[name="desiredSeniority"]').select('Graduate')
        cy.contains('button', 'Submit').click()
      })
  
      cy.wait('@postChat')
  
      cy.get('input[placeholder="Type your message..."]').type('Show me internships{enter}')
      cy.contains('PACE Bot is processing your request...').should('be.visible')
    })
  
    // it('4. Follow-up Button Interaction', () => {
    //   cy.contains('Start New Chat').click()
  
    //   cy.get('form').within(() => {
    //     cy.get('input[name="name"]').type('Ronav Pillay')
    //     cy.get('select[name="userType"]').select('Undergraduate Student')
    //     cy.get('select[name="fieldOfStudy"]').select('Computer Science')
    //     cy.get('select[name="city"]').select('Sydney')
    //     cy.get('select[name="desiredSeniority"]').select('Graduate')
    //     cy.contains('button', 'Submit').click()
    //   })
  
    //   cy.wait('@postChat')
  
    //   cy.contains('Tell me more about internships').click()
    //   cy.contains('PACE Bot is processing your request...').should('be.visible')
    // })
  
    // it('5. View Job Recommendation', () => {
    //   cy.contains('Start New Chat').click()
  
    //   cy.get('form').within(() => {
    //     cy.get('input[name="name"]').type('Ronav Pillay')
    //     cy.get('select[name="userType"]').select('Undergraduate Student')
    //     cy.get('select[name="fieldOfStudy"]').select('Computer Science')
    //     cy.get('select[name="city"]').select('Sydney')
    //     cy.get('select[name="desiredSeniority"]').select('Graduate')
    //     cy.contains('button', 'Submit').click()
    //   })
  
    //   cy.wait('@postChat')
  
    //   cy.contains('Software Engineer at Atlassian').should('be.visible')
    //   cy.contains('Work on cutting-edge software tools.').should('be.visible')
    // })
  
    // it('6. Click Job and Visit LinkedIn', () => {
    //   cy.contains('Start New Chat').click()
  
    //   cy.get('form').within(() => {
    //     cy.get('input[name="name"]').type('Ronav Pillay')
    //     cy.get('select[name="userType"]').select('Undergraduate Student')
    //     cy.get('select[name="fieldOfStudy"]').select('Computer Science')
    //     cy.get('select[name="city"]').select('Sydney')
    //     cy.get('select[name="desiredSeniority"]').select('Graduate')
    //     cy.contains('button', 'Submit').click()
    //   })
  
    //   cy.wait('@postChat')
  
    //   cy.window().then((win) => {
    //     cy.stub(win, 'open').as('windowOpen')
    //   })
  
    //   cy.contains('Software Engineer at Atlassian').click()
  
    //   cy.get('@windowOpen').should('be.calledWithMatch', /linkedin\.com/)
    // })
  
    it('7. Sidebar Open and Close', () => {
      cy.contains('☰').click()
      cy.contains('New Chat').should('be.visible')
      cy.contains('☰').click()
      cy.contains('New Chat').should('not.be.visible')
    })
  
    it('8. Settings Modal Open and Close', () => {
      cy.get('[data-testid="settings-button"]').click()
      cy.contains('Delete All Chats').should('be.visible')
      cy.get('body').click(0, 0)
      cy.wait(300)
      cy.contains('Delete All Chats').should('not.exist')
    })
  
    // it('9. Delete All Chats Modal Open and Cancel', () => {
    //     cy.get('[data-testid="settings-button"]').click()
    //     cy.contains('Delete All Chats').click()
    //     cy.get('div.bg-white.rounded-md.p-6').should('exist')
    //     cy.contains('h2', 'Delete All Chats').should('exist')
    //     cy.get('body').click(0, 0)
    //     cy.wait(200)
    //     cy.get('div.bg-white.rounded-md.p-6').should('not.exist')
    //   })
      
  
    // it('10. Delete Account Modal Open and Cancel', () => {
    //   cy.get('[data-testid="settings-button"]').click()
    //   cy.contains('Delete Account').click()
  
    //   cy.contains('h2', 'Delete Account').should('be.visible')
    //   cy.get('body').click(0, 0)
    //   cy.wait(200)
    //   cy.contains('h2', 'Delete Account').should('not.exist')
    // })
  
    it('11. Logout', () => {
      cy.get('[data-testid="settings-button"]').click()
      cy.contains('Log out').click()
  
      cy.url().should('include', '/login')
    })
  })
  