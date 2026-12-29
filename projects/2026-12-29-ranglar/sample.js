"use strict";

// Original landscape built from canvas paths. No network request or local image permission.
function landscape() {
  const canvas = document.createElement("canvas");
  canvas.width = 1500;
  canvas.height = 900;
  const ctx = canvas.getContext("2d");
  function path(color, d) {
    ctx.fillStyle = color;
    ctx.fill(new Path2D(d));
  }
  ctx.fillStyle = "#FFCC98";
  ctx.fillRect(0, 0, 1500, 900);
  const dark = "#193E42", pine = "#27716A", water = "#81BDB1";
  const coral = "#E87452", cream = "#FFF2CE";
  ctx.fillStyle = cream;
  ctx.beginPath();
  ctx.arc(925, 292, 174, 0, 2 * Math.PI);
  ctx.fill();
  path(cream, "M0 192H492Q527 191 505 180L407 173Q393 137 343 147Q273 96 199 157L0 177ZM1188 109H1500V61L1416 65Q1374 39 1342 84Z");
  path(coral, "M0 465L230 256L409 339L523 290L824 466L1103 285L1151 298L1397 173L1500 232V620H0Z");
  path(pine, "M0 215Q107 222 273 342T673 530L709 614H0ZM1500 320Q1340 338 1210 434T875 567L1500 630Z");
  path(water, "M0 553H1500V900H0Z");
  path(cream, "M860 554H996L951 569H1048L985 582H812L905 566H839ZM836 608H1091L993 619H789ZM890 656H1012L937 665H858ZM778 721H1036L877 728Z");
  path(pine, "M1500 553H1165L1017 568L1500 591ZM0 554H459L644 585H0ZM1097 637H1500V647ZM0 683H539L354 693H0Z");
  function tree(x, y, h, color) {
    ctx.save();
    ctx.translate(x, y);
    ctx.scale(h / 100, h / 100);
    path(color, "M-2 0V-16L-21 -13L-10 -36L-17 -34L-7 -56L-12 -54L0 -100L12 -54L7 -56L17 -34L10 -36L21 -13L2 -16V0Z");
    ctx.restore();
  }
  for (let i = 0; i < 25; i++) tree(1045 + i*20, 556, 37 + (i*39 % 60) + i*5, pine);
  path(dark, "M0 426Q152 408 306 532L576 621H0ZM1500 487Q1402 554 1314 560L1162 602H1500Z");
  for (let i = 0; i < 18; i++) tree(22 + 25*i, 596, 306 - i*15 + (i*19 % 70), dark);
  for (let i = 0; i < 9; i++) tree(1270 + 29*i, 576, 91 + i*16 + (i*29 % 60), dark);
  path(dark, "M0 671Q313 722 587 848L800 900H0ZM1500 698Q1374 788 1259 791L785 900H1500Z");
  for (const [x,y,h] of [[70,818,673],[210,851,437],[331,868,256],[1385,859,428],[1480,855,649],[1219,882,228]]) tree(x,y,h,dark);
  path(dark, "M684 699H812L790 717H709ZM746 567H751V705H746Z");
  path(coral, "M739 574V685H673Z");
  path(cream, "M757 594L811 685H757Z");
  for (const [x,y] of [[544,211],[607,185],[635,242]]) {
    ctx.save();
    ctx.translate(x,y);
    path(dark,"M-31 -8Q-13 -9 0 3Q10 -12 31 -13Q9 -4 1 13Q-11 -1 -31 -8Z");
    ctx.restore();
  }
  return canvas;
}
