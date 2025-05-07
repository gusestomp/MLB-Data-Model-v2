// src/mlbData.js

import React, { useState, useEffect } from "react";
import { Container, Row, Col, Card } from "react-bootstrap";
import "./styles/GameMatchups.css";

const GameCard = ({ game }) => {
  const convertTo12HourFormat = (time) => {
    let [hours, minutes] = time.split(":");
    hours = parseInt(hours, 10);
    const ampm = hours >= 12 ? "PM" : "AM";
    hours = hours % 12 || 12; // Convert 0 to 12 for 12 AM
    return `${hours}:${minutes} ${ampm}`;
  };

  // Formats odds properly (+/-)
  const formatOddsDisplay = (odds) => {
    if (odds !== null || odds !== undefined) {
      if (odds - Math.floor(odds) !== 0)
        return odds > 0 ? `+${odds}` : `${odds}`;
      else return odds > 0 ? `+${odds}` : odds;
    }
    return "N/A";
  };

  // Renders Away Team Odds Data
  const renderAwayOddsData = () => {
    // -> If both ML and Runline odds are found
    if (
      game.moneyline_away !== null &&
      game.moneyline_home !== null &&
      game.spread_away_odds !== null &&
      game.spread_home_odds !== null
    )
      return (
        <div className="away-odds-group">
          <div className="away-ml">
            <h5 className="odds-type-header extend_underline">ML</h5>
            <span className="odds-text-display">
              {formatOddsDisplay(game.moneyline_away)}
            </span>
          </div>
          <div className="away-spread">
            <h5 className="odds-type-header norm_underline">Run Line</h5>
            <span className="spread-text-display">
              {formatOddsDisplay(game.spread_away)}
            </span>
            <br />
            <span className="odds-text-display">
              {formatOddsDisplay(game.spread_away_odds)}
            </span>
          </div>
        </div>
      );
    // -> If only ML odds are found
    else if (
      game.moneyline_away !== null &&
      game.moneyline_home !== null &&
      game.spread_away_odds === null &&
      game.spread_home_odds === null
    )
      return (
        <div className="away-odds-group">
          <div className="away-ml">
            <h5 className="odds-type-header extend_underline">ML</h5>
            <span className="odds-text-display">
              {formatOddsDisplay(game.moneyline_away)}
            </span>
          </div>
          <div className="moneyline-oops">
            Ain't got no Runline odds for {game.away_team_abbreviation}
          </div>
        </div>
      );
    // -> If only Runline odds are found
    else if (
      game.moneyline_away === null &&
      game.moneyline_home === null &&
      game.spread_away_odds !== null &&
      game.spread_home_odds !== null
    )
      return (
        <div class="away-odds-group">
          <div className="runline-oops">
            Ain't got ML odds for {game.away_team_abbreviation}
          </div>
          <div className="away-spread">
            <h5 className="odds-type-header norm_underline">Run Line</h5>
            <span className="spread-text-display">
              {formatOddsDisplay(game.spread_away)}
            </span>
            <br />
            <span className="odds-text-display">
              {formatOddsDisplay(game.spread_away_odds)}
            </span>
          </div>
        </div>
      );
    // -> There are no betting lines available
    else
      return (
        <div className="complete-oops">
          Sorry! Ain't got no betting lines available for{" "}
          {game.away_team_abbreviation}
        </div>
      );
  };

  // Renders Home Team Odds Data
  const renderHomeOddsData = () => {
    // -> If both ML and Runline odds are found
    if (
      game.moneyline_home !== null &&
      game.moneyline_home !== null &&
      game.spread_home_odds !== null &&
      game.spread_home_odds !== null
    )
      return (
        <div className="home-odds-group">
          <div className="home-ml">
            <h5 className="odds-type-header extend_underline">ML</h5>
            <span className="odds-text-display">
              {formatOddsDisplay(game.moneyline_home)}
            </span>
          </div>
          <div className="home-spread">
            <h5 className="odds-type-header norm_underline">Run Line</h5>
            <span className="spread-text-display">
              {formatOddsDisplay(game.spread_home)}
            </span>
            <br />
            <span className="odds-text-display">
              {formatOddsDisplay(game.spread_home_odds)}
            </span>
          </div>
        </div>
      );
    // -> If only ML odds are found
    else if (
      game.moneyline_home !== null &&
      game.moneyline_home !== null &&
      game.spread_home_odds === null &&
      game.spread_home_odds === null
    )
      return (
        <div className="home-odds-group">
          <div className="home-ml">
            <h5 className="odds-type-header extend_underline">ML</h5>
            <span className="odds-text-display">
              {formatOddsDisplay(game.moneyline_home)}
            </span>
          </div>
          <div className="runline-oops">
            Nope! Ain't got no Runline odds for {game.home_team_abbreviation}
          </div>
        </div>
      );
    // -> If only Runline odds are found
    else if (
      game.moneyline_home === null &&
      game.moneyline_home === null &&
      game.spread_home_odds !== null &&
      game.spread_home_odds !== null
    )
      return (
        <div class="home-odds-group">
          <div className="moneyline-oops">
            Sorry! No ML odds for {game.home_team_abbreviation}!
          </div>
          <div className="home-spread">
            <h5 className="odds-type-header norm_underline">Run Line</h5>
            <span className="spread-text-display">
              {formatOddsDisplay(game.spread_home)}
            </span>
            <br />
            <span className="odds-text-display">
              {formatOddsDisplay(game.spread_home_odds)}
            </span>
          </div>
        </div>
      );
    // -> There are no betting lines available
    else
      return (
        <div className="complete-oops">
          Sorry! No betting lines available for {game.home_team_abbreviation}
        </div>
      );
  };

  // Renders Game Over/Under Odds Data
  const renderOverUnderData = () => {
    // -> If game totals odds are found
    if (game.over_under !== null)
      return (
        <div className="over-under-group">
          <div class="over_odds">{formatOddsDisplay(game.over_odds)}</div>
          <div class="total_num">{game.over_under}</div>
          <div class="under_odds">{formatOddsDisplay(game.under_odds)}</div>
        </div>
      );
    else return <div className="total-oops">Sorry! Ain't got no O/U odds!</div>;
  };

  // Renders Game Box Score (Final)
  const renderInningsData = () => {
    if (!game.innings_data || game.innings_data.length === 0) return null;
    const totalAway = game.innings_data.reduce(
      (acc, inning) => ({
        runs: acc.runs + inning.away_team_runs,
        hits: acc.hits + inning.away_team_hits,
        errors: acc.errors + inning.away_team_errors,
        lob: acc.lob + inning.away_left_on_base,
      }),
      { runs: 0, hits: 0, errors: 0, lob: 0 }
    );

    const totalHome = game.innings_data.reduce(
      (acc, inning) => ({
        runs: acc.runs + inning.home_team_runs,
        hits: acc.hits + inning.home_team_hits,
        errors: acc.errors + inning.home_team_errors,
        lob: acc.lob + inning.home_left_on_base,
      }),
      { runs: 0, hits: 0, errors: 0, lob: 0 }
    );

    return (
      <div className="innings-data-table">
        {/* Inning Number Row */}
        <div className="innings-data-row">
          <div className="innings-data-cell"></div>
          {game.innings_data.map((inning, index) => (
            <div className="innings-data-cell innings-data-header" key={index}>
              {inning.inning_number}
            </div>
          ))}
          <div className="innings-data-cell innings-data-header">R</div>
          <div className="innings-data-cell innings-data-header">H</div>
          <div className="innings-data-cell innings-data-header">E</div>
          <div className="innings-data-cell innings-data-header">LOB</div>
        </div>

        {/* Away Team Runs Row */}
        <div className="innings-data-row">
          <div className="innings-data-cell innings-data-header">
            {game.away_team_abbreviation}
          </div>
          {game.innings_data.map((inning, index) => (
            <div className="innings-data-cell" key={index}>
              {inning.away_team_runs}
            </div>
          ))}
          <div className="innings-data-cell">{totalAway.runs}</div>
          <div className="innings-data-cell">{totalAway.hits}</div>
          <div className="innings-data-cell">{totalAway.errors}</div>
          <div className="innings-data-cell">{totalAway.lob}</div>
        </div>

        {/* Home Team Runs Row */}
        <div className="innings-data-row">
          <div className="innings-data-cell innings-data-header">
            {game.home_team_abbreviation}
          </div>
          {game.innings_data.map((inning, index) => (
            <div className="innings-data-cell" key={index}>
              {inning.home_team_runs !== null ? inning.home_team_runs : "x"}
            </div>
          ))}
          <div className="innings-data-cell">{totalHome.runs}</div>
          <div className="innings-data-cell">{totalHome.hits}</div>
          <div className="innings-data-cell">{totalHome.errors}</div>
          <div className="innings-data-cell">{totalHome.lob}</div>
        </div>
      </div>
    );
  };

  // Renders Game Final O/U Odds
  const getFinalOverUnder = () => {
    if (game.game_status === "F") {
      // -> Check if odds are available for given game
      if (
        game.over_under === null ||
        game.over_odds === null ||
        game.under_odds === null
      ) {
        return null;
      }
      const underWinner =
        game.away_runs_scored + game.home_runs_scored < game.over_under;
      const overWinner =
        game.away_runs_scored + game.home_runs_scored > game.over_under;
      const pushWinner =
        game.away_runs_scored + game.home_runs_scored == game.over_under;

      // -> If game total goes under
      if (underWinner) {
        const awayOutcome = game.under_odds > 0 ? "unlikely" : "easily";
        return (
          <>
            <h5 className="game-odds-recap">
              <strong>u{game.over_under}</strong> @{" "}
              <strong>{formatOddsDisplay(game.under_odds)}</strong>{" "}
              {awayOutcome} hits!
            </h5>
          </>
        );
      }
      // -> If game total goes over
      else if (overWinner) {
        const homeOutcome = game.over_odds > 0 ? "unlikely" : "easily";
        return (
          <>
            <h5 className="game-odds-recap">
              <strong>o{game.over_under}</strong> @{" "}
              <strong>{formatOddsDisplay(game.over_odds)}</strong> {homeOutcome}{" "}
              hits!
            </h5>
          </>
        );
      }
      // -> If game total pushes
      else if (pushWinner) {
        return (
          <>
            <h5 className="game-odds-recap">
              O/U: <strong>{game.over_under}</strong> pushed.
            </h5>
          </>
        );
      } else return null;
    }
  };

  // Renders Game Final Moneyline Odds
  const getFinalMoneyline = () => {
    if (game.game_status === "F") {
      const awayGameWinner = game.away_runs_scored > game.home_runs_scored;
      const homeGameWinner = game.away_runs_scored < game.home_runs_scored;
      // -> If away team wins
      if (awayGameWinner) {
        if (game.moneyline_away === null) {
          return (
            <>
              <h5 className="game-odds-recap">
                <strong>{game.away_team_abbreviation}</strong> wins on the road
              </h5>
            </>
          );
        }
        const awayOutcome = game.moneyline_away > 0 ? "dogs" : "favorites";
        return (
          <>
            <h5 className="game-odds-recap">
              <strong>{game.away_team_abbreviation}</strong> wins on the road as{" "}
              {formatOddsDisplay(game.moneyline_away)} {awayOutcome}!
            </h5>
          </>
        );
      }
      // -> If home team wins
      else if (homeGameWinner) {
        if (game.moneyline_home === null) {
          return (
            <>
              <h5 className="game-odds-recap">
                <strong>{game.home_team_abbreviation}</strong> win at home
              </h5>
            </>
          );
        }
        const homeOutcome = game.moneyline_home > 0 ? "dogs" : "favorites";
        return (
          <>
            <h5 className="game-odds-recap">
              <strong>{game.home_team_abbreviation}</strong> wins at home as{" "}
              {formatOddsDisplay(game.moneyline_home)} {homeOutcome}!
            </h5>
          </>
        );
      } else {
        return null;
      }
    }
  };

  // Renders Game Final Runline Odds
  const getFinalRunline = () => {
    if (game.game_status === "F") {
      const awaySpreadFavorite = game.spread_away < 0;
      const homeSpreadFavorite = game.spread_home < 0;

      const awaySpreadWinner =
        game.away_runs_scored - game.home_runs_scored >= 2;
      const homeSpreadWinner =
        game.home_runs_scored - game.away_runs_scored >= 2;

      // -> If away team wins and covers the spread
      if (awaySpreadFavorite && awaySpreadWinner) {
        if (game.spread_away === null || game.spread_away_odds === null) {
          return null;
        }
        return (
          <>
            <h5 className="game-odds-recap">
              <strong>{game.away_team_abbreviation}</strong> cashes the{" "}
              <strong>{game.spread_away}</strong> run line at{" "}
              <strong>{formatOddsDisplay(game.spread_away_odds)}</strong>
            </h5>
          </>
        );
      }
      // -> If home team wins and covers the spread
      else if (homeSpreadFavorite && homeSpreadWinner) {
        if (game.spread_home === null || game.spread_home_odds === null) {
          return null;
        }
        return (
          <>
            <h5 className="game-odds-recap">
              <strong>{game.home_team_abbreviation}</strong> cashes the{" "}
              <strong>{game.spread_home}</strong> run line at{" "}
              <strong>{formatOddsDisplay(game.spread_home_odds)}</strong>
            </h5>
          </>
        );
      } else {
        return null;
      }
    }
  };

  // Renders Game Card Info Depending on Game Status
  const renderGameInfo = () => {
    switch (game.game_status) {
      // => SCHEDULED GAMES (NOT STARTED)
      case "S":
        return (
          <>
            <div className="game-status">{game.game_status}</div>
            <div className="oddsParentDiv">
              <div className="idk">{renderAwayOddsData()}</div>
              <div className="idk">{renderOverUnderData()}</div>
              <div className="idk">{renderHomeOddsData()}</div>
              {/* <div className="pitch-starter-away">test away</div>
              <div className="pitch-starter-home">test home</div> */}
            </div>
          </>
        );

      // => IN PROGRESS / LIVE GAMES
      case "L":
        return (
          <>
            <div className="game-status">{game.game_status}</div>
            <div className="live-status-holder">
              <div className="away-score-live">{game.away_runs_scored}</div>
              <div className="home-score-live">{game.home_runs_scored}</div>
            </div>
          </>
        );

      // => POSTPONED GAMES
      case "P":
        return (
          <>
            <div className="away-score-dq">{game.away_runs_scored}</div>
            <div className="game-status">{game.game_status}</div>
            <div className="home-score-dq">{game.home_runs_scored}</div>
            <div className="postponed">Postponed</div>
          </>
        );

      // => COMPLETED / FINAL GAMES
      case "F":
        return (
          <>
            <div className="game-final-holder">
              <div className="away-final-score">{game.away_runs_scored}</div>
              <div className="final-dec">F/{game.total_innings}</div>
              <div className="home-final-score">{game.home_runs_scored}</div>
            </div>
            <div className="recap-holder">
              {getFinalMoneyline()}
              {getFinalOverUnder()}
              {getFinalRunline()}
            </div>
            {renderInningsData()}
          </>
        );

      default:
        return null;
    }
  };

  return (
    <Col lg={4} md={6} sm={12}>
      <Card className="col-md-auto">
        {/* <p className="test25"></p>
        <p className="test50"></p>
        <p className="test75"></p>
        <p className="test100"></p> */}
        <Card.Body>
          <div className="game-venue">{game.venue_name}</div>
          <div className="game-time">
            {convertTo12HourFormat(game.local_scheduled_time)}
          </div>
          <div
            className="matchup-holder"
            style={{
              background: `linear-gradient(90deg, ${game.away_team_primary_color}, ${game.home_team_primary_color})`,
            }}
          >
            <div className="away-team vt323-regular">
              {game.away_team_abbreviation}
            </div>
            <div className="versus vt323-regular">vs</div>
            <div className="home-team vt323-regular">
              {game.home_team_abbreviation}
            </div>
          </div>
          {renderGameInfo()}
        </Card.Body>
      </Card>
    </Col>
  );
};

function MLBData({ selectedDate }) {
  const [data, setData] = useState([]);

  useEffect(() => {
    async function fetchData() {
      try {
        const response = await fetch(
          `http://localhost:4000/api/games?date=${selectedDate}`
        );
        if (!response.ok) {
          throw new Error("Failed to fetch data from the server");
        }
        const jsonData = await response.json();
        // Debug: log the fetched data
        console.log("Fetched data:", jsonData);
        setData(jsonData.rows);
      } catch (error) {
        console.error("Error fetching data:", error);
      }
    }

    fetchData();
  }, [selectedDate]);

  return (
    <Container>
      <Row>
        {data.length > 0 ? (
          data.map((item, index) => <GameCard key={index} game={item} />)
        ) : (
          <Col>
            <h4 className="text-center">
              There are unfortunately no MLB games to bet on today...
            </h4>
          </Col>
        )}
      </Row>
    </Container>
  );
}

export default MLBData;
