var numGames = 0;

const { Client } = require("pg");

const client = new Client({
  host: "localhost",
  user: "postgres",
  port: "5432",
  password: "tito",
  database: "mlb_data",
});

client.connect();

client.query(
  "select COUNT(*) from games where date(scheduled_date) = (current_date at time zone 'MST')::date",
  (err, res) => {
    if (!err) {
      // console.log(res.rows);
      numGames = res.rows;
    } else {
      console.log(err.message);
    }
    client.end;
  }
);

// Add Card
var addCols = function (numGames) {
  for (var i = 1; i <= num; i++) {
    var myCol = $(
      '<div class="col-sm-6 col-md-4 col-lg-3 col-xl-2 pb-4"></div>'
    );
    var myPanel = $(
      '<div class="card border-info" id="' +
        i +
        'Panel"><div class="card-body"><div class="h4 card-title"><span>Card ' +
        i +
        ' 👀</span><button type="button" class="close" data-target="#' +
        i +
        'Panel" data-dismiss="alert"><span>&times;</span></button></div><p>Some text in ' +
        i +
        ' </p><img src="//placehold.it/50/eeeeee" class="rounded rounded-circle"></div></div>'
    );
    myPanel.appendTo(myCol);
    myCol.appendTo("#contentPanel");
  }
};
