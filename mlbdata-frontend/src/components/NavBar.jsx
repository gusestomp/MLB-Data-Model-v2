// src/components/NavBar.jsx

import React from "react";
import { NavLink } from "react-router-dom";
import { ReactComponent as MLBlogo } from "../mlb_logo.svg";
import "../styles/NavBar.css";

const NavBar = () => {
  return (
    <nav className="navbar">
      <div className="container">
        <div className="logo">
          <NavLink to="/">
            <MLBlogo />
          </NavLink>
        </div>
        <div className="nav-elements">
          <ul>
            <li>
              <NavLink to="/">Games</NavLink>
            </li>
            <li>
              <NavLink to="/teams">Standings</NavLink>
            </li>
            <li>
              <NavLink to="/players">Players</NavLink>
            </li>
            <li>
              <NavLink to="/contact">Contact</NavLink>
            </li>
          </ul>
        </div>
      </div>
    </nav>
  );
};

export default NavBar;
