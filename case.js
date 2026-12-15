// Case data for the Bull Moose Case prototype: the clues on Third Street, the suspects, and which
// evidence breaks which lie. Kept apart from the game code so it can grow scene by scene.
// kind: 'item' = something you can pocket (goes in the Bag); every clue can also be jotted (Notepad).
window.CASE = {
  suspects: {
    schrank: { name: 'John Schrank', role: 'The shooter, in custody', blurb: 'A New York saloonkeeper, 36, seized at the scene with the revolver in his hand. He says he acted alone.' },
    morgan: { name: 'J. P. Morgan', role: 'Banker', blurb: 'Financier whose steel and railroad trusts the Colonel has attacked all autumn.' },
    baer: { name: 'George Baer', role: 'Railroad president', blurb: 'Head of the Reading Railroad, who faced the Colonel in the 1902 coal strike.' },
    armour: { name: 'J. Ogden Armour', role: 'Meatpacker', blurb: 'Chicago packing-house owner; the Colonel signed the meat inspection law in 1906.' },
    taft: { name: 'William Howard Taft', role: 'The President', blurb: 'The Colonel\'s old friend, now his opponent for the Republican vote.' },
  },
  clues: {
    case: {
      kind: 'item', title: 'A steel spectacle case', kicker: 'Evidence · sidewalk by the motor car', icon: 'case', image: 'assets/intrigue/spectacle_case.png',
      body: '<p>Dented deep at one end, as if struck hard enough to fold the metal. The lenses inside are whole.</p><p>The Colonel carried a case like this in his breast pocket, beside the folded pages of tonight\'s speech.</p>',
      note: 'A steel spectacle case, dented deep at one end, lay on the sidewalk by the motor car.', tags: ['schrank'],
    },
    news: {
      kind: 'fact', title: 'The evening paper', kicker: 'Evidence · corner newsstand', icon: 'paper', image: 'assets/items/evening_paper.png',
      body: '<p>A stack of the evening edition, still bundled. The front page announces that Colonel Roosevelt will speak tonight at the Auditorium.</p><p>Anyone who bought a copy knew where he was staying and when he would leave.</p>',
      note: 'The evening papers printed where the Colonel would speak tonight. His movements were no secret.', tags: ['schrank'],
    },
    bill: {
      kind: 'item', title: 'A trampled handbill', kicker: 'Evidence · the curb, outside the hotel', icon: 'bill', image: 'assets/items/trampled_handbill.png',
      body: '<p>A Progressive Party handbill, muddy with boot prints: <i>Hear Colonel Roosevelt, the Auditorium, Monday evening.</i></p><p>Hundreds were handed out on the street today. This one has a time pencilled on the back in a careful hand: <i>8 o\'clock. Gilpatrick.</i></p>',
      note: 'A Progressive handbill with "8 o\'clock. Gilpatrick." pencilled on the back. Someone knew when he would come out.', tags: ['schrank'],
    },
    note: {
      kind: 'item', title: 'A torn page of notes', kicker: 'Evidence · by the hotel door', icon: 'note', image: 'assets/items/torn_note.png',
      body: '<p>Half a sheet from a cheap pad, folded small, in cramped, tidy writing. Most is torn away. What remains reads: <i>...any man looking for a third term ought to be shot...</i></p><p>The police found pages like this in the shooter\'s pockets.</p><p class="src">The line is from Schrank\'s real notes, which were on him. Dropping a page here is part of the game.</p>',
      note: 'A torn page: "any man looking for a third term ought to be shot". Same words as the notes in Schrank\'s pockets.', tags: ['schrank'],
    },
    register: {
      kind: 'item', title: 'The hotel register', kicker: 'Evidence · front desk, Hotel Gilpatrick', icon: 'note', thumb: 'assets/lobby/register_page.png',
      body: '<img src="assets/lobby/register_page.png" alt="The open hotel register" style="display:block;width:100%;max-width:420px;margin:0 auto 10px"><p>The register, open at tonight\'s page: travelling men, a couple from Racine, a supper party upstairs under the Colonel\'s name.</p><p>No lone traveller from New York signed it this week. The shooter took no room here: he waited in the street.</p><p class="src">Game addition: the register\'s entries are invented. The Colonel did dine at the Gilpatrick before the speech.</p>',
      note: 'Hotel register: the shooter never took a room at the Gilpatrick. He waited in the street.', tags: ['schrank'],
    },
    blotter: {
      kind: 'fact', title: 'The booking ledger', kicker: 'Evidence · desk sergeant\'s bench, Central Station', icon: 'paper', image: 'assets/lobby/station_ledger.png',
      body: '<p><i>Schrank, John. Of New York. Charge: shooting Theodore Roosevelt with intent to kill. Taken at the Hotel Gilpatrick. Found on him: one .38 Colt revolver, one chamber fired; written papers.</i></p><p>The papers are not copied out. Someone has underlined <i>written papers</i> twice.</p><p class="src">The revolver and the notes in his pockets are the record. The wording of the entry is the game\'s.</p>',
      note: 'Booking ledger: Schrank of New York. A .38 Colt revolver, one shot fired, and handwritten papers in his pockets.', tags: ['schrank'],
    },
    notes: {
      kind: 'item', title: 'Schrank\'s papers', kicker: 'Evidence · taken from his pockets', icon: 'paper', image: 'assets/lobby/schrank_notes.png',
      body: '<p>Folded sheets in a cramped hand, taken from the prisoner\'s pockets. The top one is addressed <i>To the people of the United States</i>. Much is crossed out. One idea keeps coming back: no man should be President a third time.</p><p class="src">Schrank really did carry handwritten notes. This page is a recreation for the game, not his real writing.</p>',
      note: 'Schrank\'s papers: written to "the people of the United States." Again and again: no third term.', tags: ['schrank'],
    },
    program: {
      kind: 'item', title: 'Banquet program', kicker: 'Evidence · side table, the Pfister lounge', icon: 'paper', image: 'assets/pfister/banquet_program.png',
      body: '<p>A printed program for tonight\'s banquet in the Pfister\'s dining room. Toasts begin at 8:05 PM. At the head table: <i>the President of the United States</i>.</p><p class="src">The banquet is the game\'s invention: Taft was not in Milwaukee that night. See the reveal.</p>',
      note: 'Banquet program: Taft at the head table, toasts from 8:05 PM.', tags: ['taft'],
    },
    baer_letter: {
      kind: 'item', title: 'The “divine right” letter', kicker: 'Evidence · the desk in the private car', icon: 'paper', image: 'assets/items/divine_right_letter.png',
      body: '<p>His July 1902 letter from the coal strike, still on his desk ten years on: the laboring man\'s rights will be cared for <i>"not by the labor agitators, but by the Christian men to whom God in His infinite wisdom has given the control of the property interests of the country."</i></p><p>Papers mocked this “divine right” of the coal barons. It helped turn the country toward the miners and Roosevelt.</p><p class="src">The letter and its words are real (1902). This copy on his desk is the game\'s.</p>',
      note: 'Baer keeps his 1902 “divine right” letter on his desk.', tags: ['baer'],
    },
    coal_ledger: {
      kind: 'fact', title: 'A coal company ledger', kicker: 'Evidence · the table in the private car', icon: 'paper', image: 'assets/depot/settlement_ledger.png',
      body: '<p>The Reading\'s coal ledger, open at 1902, marked in red: five months of strike, then the settlement Roosevelt\'s commission gave the miners, a 10 percent raise and a nine-hour day. Roosevelt called it a Square Deal.</p><p class="src">The 1902 strike and the commission\'s award (10% raise, 9-hour day) are real. The ledger is the game\'s.</p>',
      note: 'Coal ledger: 1902 strike, TR forced a 10% raise and a nine-hour day.', tags: ['baer'],
    },
    coal_handbill: {
      kind: 'item', title: 'A lump of coal in a handbill', kicker: 'Evidence · the baggage cart', icon: 'paper', image: 'assets/depot/coal_handbill.png',
      body: '<p>Anthracite coal in a 1902 strike handbill: Pennsylvania\'s miners ask the public to back them for better pay and shorter hours.</p><p>Roosevelt brought both sides to the White House, the first President to step into a strike for a fair deal.</p><p class="src">The 1902 anthracite strike is real. This handbill is the game\'s.</p>',
      note: 'Coal wrapped in a 1902 strike handbill, on Baer\'s baggage cart.', tags: ['baer'],
    },
    porter_log: {
      kind: 'item', title: 'The porter\'s log', kicker: 'Evidence · the cabinet in the private car', icon: 'paper', image: 'assets/depot/porters_log.png',
      body: '<p>The car porter\'s log for tonight, in a neat hand. One line stands out: <b>Mr. Baer at the Gilpatrick, 7:40 PM.</b></p><p class="src">An invented document.</p>',
      note: 'Porter\'s log: "Mr. Baer at the Gilpatrick, 7:40 PM."', tags: ['baer'],
    },
    clip_northern: {
      kind: 'fact', title: '"Supreme Court Smashes Northern Securities"', kicker: 'Evidence · the clippings wall, 1904', icon: 'paper', image: 'assets/news/clip_northern_securities.png',
      body: '<p>March 1904. The Supreme Court rules 5 to 4 that J. P. Morgan\'s Northern Securities railroad trust broke the Sherman Antitrust Act and must be broken up. Roosevelt\'s first great trust case.</p><p class="src">The case and the 5 to 4 ruling are real. The clipping is a recreation.</p>',
      note: '1904: Supreme Court breaks up Morgan\'s Northern Securities, 5 to 4.', tags: ['morgan'],
    },
    clip_steel: {
      kind: 'fact', title: '"Government Sues U.S. Steel"', kicker: 'Evidence · the clippings wall, 1911', icon: 'paper', image: 'assets/news/clip_us_steel.png',
      body: '<p>October 1911. Taft\'s Justice Department sues U.S. Steel to break it up. The suit points to a 1907 deal that Roosevelt himself had allowed, and Roosevelt takes it as an insult.</p><p class="src">The suit is real. The clipping is a recreation.</p>',
      note: '1911: Taft sues U.S. Steel over a deal TR had allowed; TR is furious.', tags: ['taft', 'morgan'],
    },
    clip_rat: {
      kind: 'fact', title: '"Taft: Even a Rat in a Corner Will Fight"', kicker: 'Evidence · the clippings wall, 1912', icon: 'paper', image: 'assets/news/clip_rat_in_corner.png',
      body: '<p>Spring 1912. Campaigning against his old friend for the Republican nomination, President Taft says Roosevelt has driven him to it: even a rat in a corner will fight.</p><p class="src">Taft\'s words are real (1912). The clipping is a recreation.</p>',
      note: '1912: Taft says "even a rat in a corner will fight."', tags: ['taft'],
    },
    clip_pinchot: {
      kind: 'fact', title: '"Pinchot Fired"', kicker: 'Evidence · the clippings wall, 1910', icon: 'paper', image: 'assets/news/clip_pinchot.png',
      body: '<p>January 1910. Taft fires Gifford Pinchot, chief of the Forest Service and Roosevelt\'s close friend, after Pinchot accuses Taft\'s Interior Secretary of giving away public lands. The break between Taft and Roosevelt begins here.</p><p class="src">The firing is real. The clipping is a recreation.</p>',
      note: '1910: Taft fires TR\'s friend Pinchot over conservation.', tags: ['taft'],
    },
    trust_notes: {
      kind: 'fact', title: 'A reporter\'s notes', kicker: 'Evidence · a reporter\'s desk', icon: 'paper', image: 'assets/items/reporters_notes.png',
      body: '<p>Pencil notes for a story: <b>Trust suits. Roosevelt, 7 yrs: about 44. Taft, 4 yrs: about 90.</b> Underlined twice: <i>so who is the trust-buster?</i></p><p class="src">The rough counts are the usual historians\' figures. The notes are the game\'s.</p>',
      note: 'Trust suits: Taft about 90 in 4 years, Roosevelt about 44 in 7.', tags: ['taft'],
    },
    baer_copy: {
      kind: 'fact', title: 'A copy of Baer\'s 1902 letter', kicker: 'Evidence · a reporter\'s desk, set out for the morning story', icon: 'paper',
      body: '<p>The paper\'s file copy of the letter George Baer wrote in 1902, during the coal strike: the rights of working men will be cared for <i>"by the Christian men to whom God in His infinite wisdom has given the control of the property interests of the country."</i></p><p class="src">The letter is real (1902). The file copy is the game\'s.</p>',
      note: 'File copy: Baer\'s 1902 “divine right” letter.', tags: ['baer'],
    },
    telegram: {
      kind: 'item', title: 'A Western Union telegram', kicker: 'Evidence · the telegraph desk, the newspaper office', icon: 'paper', image: 'assets/pfister/perkins_telegram.png',
      body: '<p>A telegram copied out at the wire desk tonight: <b>G W PERKINS WIRES ANOTHER $10,000 TO PROGRESSIVE HQ STOP</b></p><p>Perkins was J. P. Morgan\'s partner until 1910. In 1912 he was one of the biggest backers of Roosevelt\'s Progressive Party.</p><p class="src">Perkins\'s money for the Bull Moose campaign is real. This telegram is the game\'s.</p>',
      note: 'Telegram: Perkins wires another $10,000 to Progressive HQ.', tags: ['morgan'],
    },
    certificate: {
      kind: 'item', title: 'A Northern Securities share', kicker: 'Evidence · the low table by the fire', icon: 'paper', image: 'assets/pfister/stock_certificate.png',
      body: '<p>An old, cancelled share certificate of the Northern Securities Company, the railroad trust Morgan built in 1901.</p><p>Roosevelt\'s government sued to break it up, and in 1904 the Supreme Court agreed, five votes to four.</p><p class="src">The company and the 5 to 4 decision (1904) are real. This certificate is the game\'s.</p>',
      note: 'Northern Securities share: TR broke up Morgan\'s railroad trust; the Supreme Court agreed 5 to 4 in 1904.', tags: ['morgan'],
    },
    stamp: {
      kind: 'item', title: 'U.S. Inspected and Passed', kicker: 'Evidence · the inspector\'s desk', icon: 'paper', image: 'assets/packing/inspected_stamp.png',
      body: '<p>A brass hand stamp, an inkpad, and a tag: <i>U.S. Inspected and Passed</i>. A federal inspector works here now, even on the night shift.</p><p class="src">The Meat Inspection Act of 1906 put federal inspectors in packing houses that shipped meat across state lines.</p>',
      note: 'Inspector\'s stamp: since 1906, federal inspectors work inside the packing houses.', tags: ['armour'],
    },
    inspector_log: {
      kind: 'fact', title: 'The inspector\'s logbook', kicker: 'Evidence · the inspector\'s desk', icon: 'paper', image: 'assets/packing/inspector_logbook.png',
      body: '<p>Tonight\'s page: one inspector for the whole night shift. Most of the entries are rushed. One word is clear: <i>condemned</i>. Some meat was turned away.</p><p class="src">The entries are the game\'s. Too few inspectors was a real complaint after 1906.</p>',
      note: 'Inspector\'s log: one man for the whole night shift. Some meat condemned tonight.', tags: ['armour'],
    },
    rules: {
      kind: 'fact', title: 'Work rules', kicker: 'Evidence · by the time clock', icon: 'paper', image: 'assets/packing/work_rules.png',
      body: '<p>Six rules, nailed up by the time clock. Late men lose the hour. No talking on the killing floor. The company is not responsible for accidents.</p><p class="src">This sheet is a recreation for the game, written from the kind of rules packing houses posted at the time.</p>',
      note: 'Work rules: no talking, late men lose pay, and the company is "not responsible for accidents."', tags: ['armour'],
    },
    child_ledger: {
      kind: 'fact', title: 'The pay ledger', kicker: 'Evidence · the shelf under the time clock', icon: 'paper', image: 'assets/packing/pay_ledger.png',
      body: '<p>Rows of names and small sums. Some rows say only <i>boy</i>, with the smallest pay on the page.</p><p class="src">The entries are the game\'s. Boys did work in packing houses in these years.</p>',
      note: 'Pay ledger: boys on the payroll, at the lowest pay.', tags: ['armour'],
    },
    rail: {
      kind: 'fact', title: 'The broken rail', kicker: 'Evidence · the catwalk', icon: 'paper', image: 'assets/items/broken_rail.png',
      body: '<p>A length of the catwalk rail is snapped and bent, with a rope tied across the gap. A worker fell here last month, the men say. Nobody has mended it.</p><p class="src">The game\'s, but injuries like this were common in packing houses, and the injured were rarely paid for them.</p>',
      note: 'Broken catwalk rail, roped off, not mended. A man fell there last month.', tags: ['armour'],
    },
    jungle: {
      kind: 'fact', title: '"The Jungle"', kicker: 'Evidence · pinned up in the foreman\'s office', icon: 'paper', image: 'assets/packing/jungle_clipping.png',
      body: '<p>A clipping about Upton Sinclair\'s 1906 novel <i>The Jungle</i>, set in Chicago\'s stockyards. Its scenes of filth and danger shocked the country.</p><p>That same year Roosevelt pushed Congress to pass the Meat Inspection Act and the Pure Food and Drug Act.</p><p class="src">The book and the two laws are real. The clipping is the game\'s; its text is not a real article.</p>',
      note: 'The Jungle (1906) led TR to push the Meat Inspection Act and the Pure Food and Drug Act.', tags: ['armour'],
    },
    company_letter: {
      kind: 'item', title: 'A company letter', kicker: 'Evidence · the foreman\'s desk', icon: 'paper', image: 'assets/packing/company_letter.png',
      body: '<p>A letter on packers\' letterhead. Most of it is hard to read, but the meaning is plain: the firm will <i>resist</i> paying for inspectors, and fight rules that <i>hurt the trade</i>.</p><p class="src">This letter is invented for the game. It is based on something real: in 1906 the big packers fought the meat inspection law, above all over who would pay for it.</p>',
      note: 'Company letter: the packers fought TR\'s inspection law and its cost. A motive against Roosevelt.', tags: ['armour'],
    },
    prisoner: {
      kind: 'fact', title: 'The man in the cell', kicker: 'Holding cells, Central Station', icon: 'paper', image: 'assets/lobby/schrank_card.png',
      body: '<p>A heavy-set man in a worn brown suit sits on the cot, hands on his knees, looking at the floor, not at you.</p><p>His name is John Schrank. Tonight he will not answer you: the chief has him first.</p>',
      note: 'John Schrank sits in the far cell. Calm. He will not talk tonight.', tags: ['schrank'],
    },
  },
  // dialogue clues that jot themselves when you hear them
  heard: {
    'otto.saw': { text: 'Otto Kessler: the shooter pushed up within six feet and fired; a big man jumped him.', tags: ['schrank'] },
    'otto.alone': { text: 'Otto Kessler: the shooter waited alone by the hotel door. Nobody spoke to him, and nobody helped him.', tags: ['schrank'] },
    'clerk.taken': { text: 'Henry Baum (night clerk): they hustled the shooter through the lobby toward the kitchen and held him there until the police came.', tags: ['schrank'] },
    'clerk.guest': { text: 'Henry Baum: the shooter was never a guest and never came to the desk.', tags: ['schrank'] },
    'clerk.colonel': { text: 'Henry Baum: the Colonel took supper upstairs with his party, then went out the front door to his auto.', tags: [] },
    'morgan.where': { text: 'Morgan: at eight he was here at the Pfister, at cigars and cards.', tags: ['morgan'] },
    'morgan.tr': { text: 'Morgan: claims he has "nothing to do with Roosevelt\'s people anymore."', tags: ['morgan'] },
    'morgan.ns': { text: 'Morgan: calls TR "a man in a hurry"; the Court ruled against him 5 to 4.', tags: ['morgan'] },
    'taft.where': { text: 'Taft: at eight he was at the head table, giving a toast.', tags: ['taft'] },
    'taft.tr': { text: 'Taft: claims he and Roosevelt "are still friends."', tags: ['taft'] },
    'taft.race': { text: 'Taft: expects to lose to Wilson because TR has split the Republicans.', tags: ['taft'] },
    'baer.where': { text: 'Baer: claims he "never left" his rail car tonight.', tags: ['baer'] },
    'baer.strike': { text: 'Baer: still angry that TR threatened to send soldiers to run his mines in 1902.', tags: ['baer'] },
    'baer.divine': { text: 'Baer: property belongs with "those fit to manage it"; he calls it order.', tags: ['baer'] },
    'armour.why': { text: 'Armour: says he is in Milwaukee on business and came to see the night shift.', tags: ['armour'] },
    'armour.tr': { text: 'Armour: claims he has "nothing against the Colonel."', tags: ['armour'] },
    'armour.jungle': { text: 'Armour: calls The Jungle "a novel" written to make Socialists.', tags: ['armour'] },
    'sergeant.gun': { text: 'Sgt. Doyle: Schrank carried a .38 Colt revolver, one shot fired, and handwritten notes about a third term.', tags: ['schrank'] },
    'sergeant.said': { text: 'Sgt. Doyle: Schrank says McKinley\'s ghost came to him in a dream and told him to avenge his death.', tags: ['schrank'] },
    'otto.colonel': { text: 'Otto Kessler: the Colonel said "Don\'t hurt him. Bring him here," then went on to speak.', tags: [] },
  },
  // policy cards: what Roosevelt did, in his terms as president, that hit each suspect. Added to the
  // notepad (that suspect's tab, plus a note to sort on the Motive board) after the quarrel follow-up.
  policy: {
    morgan: { title: 'Trust-busting: Northern Securities', year: '1904',
      summary: 'Morgan and other owners joined their railroads into one giant trust so no one could compete. Roosevelt\'s government sued under the Sherman Antitrust Act, and in 1904 the Supreme Court broke it up.',
      why: 'His first big trust case: even the richest banker in America had to answer to the government. Roosevelt treated Morgan as a rival, not a partner.',
      real: '"Send your man to my man and they can fix it up." (Morgan to Roosevelt, 1902)',
      note: 'Policy card: TR\'s government broke up Morgan\'s Northern Securities railroad trust (1904).' },
    baer: { title: 'The Square Deal: Coal Strike', year: '1902',
      summary: 'When 147,000 coal miners struck, Roosevelt called owners and union to the White House instead of sending troops to break the strike. Miners won a 10% raise and a 9-hour day, but not recognition of their union.',
      extra: 'Also: the Hepburn Act (1906) let the government cap railroad rates.',
      why: 'Baer believed owners alone should run their property. Roosevelt forced him to bargain and threatened to have the army run his mines.',
      real: 'Workers\' rights would be protected by "the Christian men to whom God ... has given the control of the property interests of the country." (Baer, 1902)',
      note: 'Policy card: TR forced Baer to settle the 1902 coal strike; the Hepburn Act (1906) capped his rail rates.' },
    armour: { title: 'Consumer protection: Meat Inspection Act', year: '1906',
      summary: 'Upton Sinclair\'s novel The Jungle exposed filthy Chicago packinghouses; Roosevelt\'s own inspectors confirmed much of it. On June 30, 1906, Congress passed the Meat Inspection Act and the Pure Food and Drug Act, putting federal inspectors inside.',
      extra: 'Earlier, TR\'s government beat the "beef trust" in court for fixing prices (Swift & Co. v. United States, 1905). Look for the stamp and the Jungle clipping.',
      why: 'Government men now watched his plants and stamped his meat, and his sales abroad had already dropped.',
      note: 'Policy card: TR\'s Meat Inspection Act (1906) put government inspectors in Armour\'s plants.' },
    taft: { title: 'The 1912 split: Taft vs. Roosevelt', year: '1909–1912',
      summary: 'Roosevelt picked Taft in 1908, then turned on him: Taft kept tariffs high (1909), fired TR\'s friend Gifford Pinchot (1910) and sued U.S. Steel over a deal TR had allowed (1911). When the Republicans renominated Taft in 1912, Roosevelt walked out and started the Progressive ("Bull Moose") Party.',
      extra: 'See the newsroom wall: the Pinchot, U.S. Steel and "rat in a corner" clippings.',
      why: 'Roosevelt\'s party split the Republican vote, likely costing Taft the White House. Taft brought more antitrust suits than TR, but TR got the credit.',
      real: '"Even a rat in a corner will fight." (Taft, 1912)',
      note: 'Policy card: TR left the Republicans in 1912 and split Taft\'s vote with the Bull Moose Party.' },
  },
  // present one of these to the character to catch a lie. TEST ONLY for Otto (he tells no lie);
  // the suspects' real lie-breakers come with their scenes.
  lieBreakers: {
    otto: { bill: 'All right, all right. I did see him take one of those handbills off the stack, and write on it. I did not think it mattered.' },
    clerk: {}, sergeant: {}, schrank: {},
    baer: { porter_log: '... All right. I went to the hotel. I wanted to hear what he\'d say about men like me. I was in the lobby when I heard the shot. I had nothing to do with it.' },
    morgan: { telegram: 'Where did you get that? ... Very well. George Perkins is my partner, and yes, he\'s paying Roosevelt\'s bills. George thinks big business can work with government. I think George is a romantic. But I don\'t shoot my partner\'s candidate.' },
    taft: { program: '... Yes, all right, we are not friends. Not anymore. But I busted more trusts in four years than he did in seven. I didn\'t need a gun to beat him. I needed votes.' },
    armour: { company_letter: 'Where did you find that? ... Very well. The houses fought that law, and the Colonel\'s men called us a trust. I will not pretend I love him. But a man who wants Roosevelt beaten votes against him. He does not hand a madman a pistol.' },
  },
  // which seal each clue wears (casebook.js draws it): the man the clue is ABOUT, never a verdict. 'history' = background, not tied to the night.
  // A clue left out (rival_notebook: it lists all five) gets no seal. Change a seal here, and only here.
  mark: {
    case: 'schrank', news: 'schrank', bill: 'schrank', note: 'schrank', register: 'schrank', blotter: 'schrank', notes: 'schrank', prisoner: 'schrank', crank_wire: 'schrank',
    clip_northern: 'morgan', telegram: 'morgan', certificate: 'morgan', wire_proof: 'morgan',
    baer_letter: 'baer', coal_ledger: 'baer', coal_handbill: 'baer', porter_log: 'baer', baer_copy: 'baer',
    stamp: 'armour', inspector_log: 'armour', child_ledger: 'armour', rail: 'armour', company_letter: 'armour',
    program: 'taft', clip_steel: 'taft', clip_rat: 'taft', clip_pinchot: 'taft', trust_notes: 'taft',
    jungle: 'history', rules: 'history',
  },
  noLie: { otto: 'Can\'t say that means anything to me, Detective.', clerk: 'I could not tell you a thing about that, Detective.', sergeant: 'Means nothing to me. Put it in a report.', armour: 'I fail to see what that has to do with me, Detective.', morgan: 'That is nothing to me, Detective.', baer: 'I see nothing in that worth my time.', taft: 'I am afraid I cannot help you with that.' },
};
