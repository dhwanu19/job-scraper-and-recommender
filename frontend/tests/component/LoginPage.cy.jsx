/* eslint-disable no-undef */
/* eslint-env cypress */
 /// <reference types="cypress" />

import React from 'react'
import { mount } from '@cypress/react'
import { MemoryRouter, Routes, Route } from 'react-router-dom'
import LoginPage from '../../src/pages/auth/LoginPage'
import ForgotPasswordPage from '../../src/pages/auth/ForgotPasswordPage'
import RegisterPage from '../../src/pages/auth/RegisterPage'

describe('Login Page Component Tests', () => {
    beforeEach(() => {
        window.localStorage.clear()
    })

    it('Test [All Components are rendered on screen]', () => {
        mount(
        <MemoryRouter initialEntries={['/login']}>
            <Routes>
            <Route path="/login" element={<LoginPage />} />
            </Routes>
        </MemoryRouter>
        )
        cy.contains('Log In').should('be.visible')
        cy.get('input[type="email"]').should('exist').and('have.attr', 'placeholder', 'Email address')
        cy.get('input[type="password"]').should('exist').and('have.attr', 'placeholder', 'Password')
        cy.contains('button', 'Continue').should('exist')
        cy.contains('Forgot password?').should('exist')
        cy.contains("Don't have an account?").should('exist')
        cy.contains('Sign Up').should('exist')
    })

    // forget password goes to forget password page
    it('Test [Forget Pass Button Renders Correct Page]', () => {
        mount(
        <MemoryRouter initialEntries={['/forgot-password']}>
            <Routes>
            <Route path="/forgot-password" element={<ForgotPasswordPage />} />
            </Routes>
        </MemoryRouter>
        )
    
        cy.contains('h2', 'Forgot Password').should('be.visible')
    
        cy.get('input[type="email"]').should('exist').and('have.attr', 'placeholder', 'Enter your email address')
        cy.contains('button', 'Send Reset Link').should('be.visible')
    })
    

    // sign up goes to register page 
    it('Test [Sign Up Button for unregistered user]', () => {
        mount(
        <MemoryRouter initialEntries={['/login']}>
            <Routes>
            <Route path="/login" element={<LoginPage />} />
            <Route path="/register" element={<RegisterPage />} />
            </Routes>
        </MemoryRouter>
        )
    
        cy.contains('Sign Up').click()
        cy.contains('h2', 'Sign Up').should('be.visible')
    
        cy.get('input[type="email"]').should('exist')
        .and('have.attr', 'placeholder', 'Email address')
    
        // check the password fields
        cy.get('input[placeholder="Create Password"]').should('exist')
        cy.get('input[placeholder="Retype Password"]').should('exist')
    })
    
    // // Fail login error message
    // it('Test [Display error if not registered]', () => {
    //     mount(
    //     <MemoryRouter initialEntries={['/login']}>
    //         <Routes>
    //         <Route path="/login" element={<LoginPage />} />
    //         </Routes>
    //     </MemoryRouter>
    //     )
    
    //     // Fill in invalid credentials
    //     cy.get('input[type="email"]').type('wrong@example.com')
    //     cy.get('input[type="password"]').type('badpassword')
    
    //     // Submit the form
    //     cy.contains('button', 'Continue').click()
    
    //     // Error message display for an non-verified user
    //     cy.contains('Invalid Login. Please try again!').should('be.visible')
    // })

    it('Test [No Input Check]', () => {
        mount(
        <MemoryRouter initialEntries={['/login']}>
            <Routes>
            <Route path="/login" element={<LoginPage />} />
            </Routes>
        </MemoryRouter>
        )
    
        cy.contains('button', 'Continue').click()
        cy.get('input:invalid').should('have.length', 2)

        cy.get('input[placeholder="Email address"]').then($el => {
        expect($el[0].checkValidity()).to.be.false
        expect($el[0].validationMessage).to.not.be.empty
        })

        cy.get('input[placeholder="Password"]').then($el => {
        expect($el[0].checkValidity()).to.be.false
        expect($el[0].validationMessage).to.not.be.empty
        })
    })
})