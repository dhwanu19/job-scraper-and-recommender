/* eslint-disable no-undef */
/* eslint-env cypress */
/// <reference types="cypress" />/

import React from 'react'
import { mount } from '@cypress/react'
import { MemoryRouter, Routes, Route } from 'react-router-dom'
import RegisterPage from '../../src/pages/auth/RegisterPage'
import LoginPage from '../../src/pages/auth/LoginPage'

describe('Register Page Component Tests', () => {
  beforeEach(() => {
    window.localStorage.clear()
  })

  it('Test [All Components are rendered on screen]', () => {
    mount(
      <MemoryRouter initialEntries={['/register']}>
        <Routes>
          <Route path="/register" element={<RegisterPage />} />
        </Routes>
      </MemoryRouter>
    )

    cy.contains('h2', 'Sign Up').should('be.visible')
    cy.get('input[type="email"]').should('exist')
      .and('have.attr', 'placeholder', 'Email address')
      
    cy.get('input[placeholder="Create Password"]').should('exist')
    cy.get('input[placeholder="Retype Password"]').should('exist')

    cy.contains('button', 'Continue').should('exist')
    cy.contains('Already have an account?').should('exist')
    cy.contains('Log In').should('exist')
  })

    it('Test [Login Button for registered user]', () => {
        mount(
        <MemoryRouter initialEntries={['/register']}>
            <Routes>
            <Route path="/register" element={<RegisterPage />} />
            <Route path="/login" element={<LoginPage />} />
            </Routes>
        </MemoryRouter>
        )
    
        cy.contains('Log In').click()
        cy.contains('h2', 'Log In').should('be.visible')
        cy.get('input[type="email"]').should('exist').and('have.attr', 'placeholder', 'Email address')
        cy.get('input[type="password"]').should('exist').and('have.attr', 'placeholder', 'Password')
    })


    it('Test [No Input Check]', () => {
        mount(
        <MemoryRouter initialEntries={['/register']}>
            <Routes>
            <Route path="/register" element={<RegisterPage />} />
            </Routes>
        </MemoryRouter>
        )
    
        cy.contains('button', 'Continue').click()
        cy.get('input:invalid').should('have.length', 3)

        cy.get('input[placeholder="Email address"]').then($el => {
        expect($el[0].checkValidity()).to.be.false
        expect($el[0].validationMessage).to.not.be.empty
        })

        cy.get('input[placeholder="Create Password"]').then($el => {
        expect($el[0].checkValidity()).to.be.false
        expect($el[0].validationMessage).to.not.be.empty
        })
        cy.get('input[placeholder="Retype Password"]').then($el => {
            expect($el[0].checkValidity()).to.be.false
            expect($el[0].validationMessage).to.not.be.empty
        })
    })

    it('Test [Display error when the password is too short]', () => {
        mount(
          <MemoryRouter initialEntries={['/register']}>
            <Routes>
              <Route path="/register" element={<RegisterPage />} />
            </Routes>
          </MemoryRouter>
        )
        cy.get('input[placeholder="Email address"]').type('ronav@password.test')
        cy.get('input[placeholder="Create Password"]').type('ron123')      
        cy.get('input[placeholder="Retype Password"]').type('ron123')
    
        cy.contains('button', 'Continue').click()
    
        cy.contains(
          'Password must be 8-20 characters and include at least one number.'
        ).should('be.visible')
    })

    it('Test [Display error when the password has no numbers]', () => {
        mount(
          <MemoryRouter initialEntries={['/register']}>
            <Routes>
              <Route path="/register" element={<RegisterPage />} />
            </Routes>
          </MemoryRouter>
        )
    
        cy.get('input[placeholder="Email address"]').type('ronav@password.test')
        cy.get('input[placeholder="Create Password"]').type('ronav')     
        cy.get('input[placeholder="Retype Password"]').type('ronav')
    
        cy.contains('button', 'Continue').click()
    
        cy.contains(
          'Password must be 8-20 characters and include at least one number.'
        ).should('be.visible')
    })

    it('Test [Display error when the passwords do not match each other]', () => {
        mount(
          <MemoryRouter initialEntries={['/register']}>
            <Routes>
              <Route path="/register" element={<RegisterPage />} />
            </Routes>
          </MemoryRouter>
        )

        cy.get('input[placeholder="Email address"]').type('ronav@password.test')
        cy.get('input[placeholder="Create Password"]').type('ronav')
        cy.get('input[placeholder="Retype Password"]').type('pillay')
    
        cy.contains('button', 'Continue').click()
    
        cy.contains('Passwords do not match.').should('be.visible')
    })
})