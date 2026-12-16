// Manx Gaelic words for the home page "Manx word of the day".
// Each day everyone gets the same word; the three wrong answers come from the
// same group so the choice isn't too easy. Notes are shown after answering.

export type ManxWord = { manx: string; english: string; group: string; note?: string };

export const WORDS: ManxWord[] = [
  // Greetings and phrases
  { manx: 'Moghrey mie', english: 'Good morning', group: 'phrase' },
  { manx: 'Fastyr mie', english: 'Good afternoon', group: 'phrase', note: 'Fastyr is the afternoon and evening.' },
  { manx: 'Oie vie', english: 'Good night', group: 'phrase' },
  { manx: 'Gura mie ayd', english: 'Thank you', group: 'phrase', note: 'Said to one person. To more than one, say "Gura mie eu".' },
  { manx: 'Slane lhiat', english: 'Goodbye', group: 'phrase', note: 'Literally "health with you".' },
  { manx: 'Failt erriu', english: 'Welcome', group: 'phrase', note: "You'll see it on signs as you arrive on the island." },
  { manx: "Kys t'ou?", english: 'How are you?', group: 'phrase' },
  { manx: 'Ta mee braew', english: "I'm fine", group: 'phrase' },
  { manx: 'Traa dy liooar', english: 'Time enough', group: 'phrase', note: "The famous Manx motto: there's no rush." },
  { manx: 'Nollick Ghennal', english: 'Merry Christmas', group: 'phrase', note: 'Nollick is Christmas.' },
  { manx: 'Blein Vie Noa', english: 'Happy New Year', group: 'phrase' },

  // Places
  { manx: 'Ellan Vannin', english: 'Isle of Man', group: 'place', note: 'The island of Mannin, linked to the sea god Manannan.' },
  { manx: 'Doolish', english: 'Douglas', group: 'place', note: 'From the "dark water" of the Dhoo and Glass rivers that meet there.' },
  { manx: 'Rhumsaa', english: 'Ramsey', group: 'place', note: 'From the Old Norse for "wild garlic river".' },
  { manx: 'Purt ny h-Inshey', english: 'Peel', group: 'place', note: 'Means "port of the island", after St Patrick\'s Isle.' },
  { manx: 'Balley Chashtal', english: 'Castletown', group: 'place', note: 'Literally "castle town", after Castle Rushen.' },
  { manx: 'Purt le Moirrey', english: 'Port St Mary', group: 'place', note: 'Means "Mary\'s port".' },
  { manx: 'Purt Çhiarn', english: 'Port Erin', group: 'place' },
  { manx: 'Laksaa', english: 'Laxey', group: 'place', note: 'From the Old Norse for "salmon river".' },

  // Days
  { manx: 'Jelune', english: 'Monday', group: 'day' },
  { manx: 'Jemayrt', english: 'Tuesday', group: 'day' },
  { manx: 'Jecrean', english: 'Wednesday', group: 'day' },
  { manx: 'Jerdein', english: 'Thursday', group: 'day' },
  { manx: 'Jeheiney', english: 'Friday', group: 'day' },
  { manx: 'Jesarn', english: 'Saturday', group: 'day' },
  { manx: 'Jedoonee', english: 'Sunday', group: 'day' },

  // Months
  { manx: 'Jerrey Geuree', english: 'January', group: 'month', note: 'Literally "end of winter".' },
  { manx: 'Toshiaght Arree', english: 'February', group: 'month', note: 'Literally "start of spring".' },
  { manx: 'Mart', english: 'March', group: 'month' },
  { manx: 'Averil', english: 'April', group: 'month' },
  { manx: 'Boaldyn', english: 'May', group: 'month' },
  { manx: 'Mean Souree', english: 'June', group: 'month', note: 'Literally "middle of summer".' },
  { manx: 'Jerrey Souree', english: 'July', group: 'month', note: 'Literally "end of summer".' },
  { manx: 'Luanistyn', english: 'August', group: 'month' },
  { manx: 'Mean Fouyir', english: 'September', group: 'month', note: 'Literally "middle of autumn".' },
  { manx: 'Jerrey Fouyir', english: 'October', group: 'month', note: 'Literally "end of autumn".' },
  { manx: 'Mee Houney', english: 'November', group: 'month' },
  { manx: 'Mee ny Nollick', english: 'December', group: 'month', note: 'Literally "month of Christmas".' },

  // Numbers
  { manx: 'Nane', english: 'One', group: 'number' },
  { manx: 'Jees', english: 'Two', group: 'number' },
  { manx: 'Tree', english: 'Three', group: 'number', note: "Like the three legs on the island's flag." },
  { manx: 'Kiare', english: 'Four', group: 'number' },
  { manx: 'Queig', english: 'Five', group: 'number' },
  { manx: 'Shey', english: 'Six', group: 'number' },
  { manx: 'Shiaght', english: 'Seven', group: 'number' },
  { manx: 'Hoght', english: 'Eight', group: 'number' },
  { manx: 'Nuy', english: 'Nine', group: 'number' },
  { manx: 'Jeih', english: 'Ten', group: 'number' },

  // Colours
  { manx: 'Jiarg', english: 'Red', group: 'colour' },
  { manx: 'Gorrym', english: 'Blue', group: 'colour' },
  { manx: 'Glass', english: 'Green', group: 'colour', note: 'Also used for grey, like the Glass river in Douglas.' },
  { manx: 'Buigh', english: 'Yellow', group: 'colour' },
  { manx: 'Dhoo', english: 'Black', group: 'colour', note: 'As in the Dhoo river in Douglas.' },
  { manx: 'Bane', english: 'White', group: 'colour' },

  // Seasons, weather and sky
  { manx: 'Geurey', english: 'Winter', group: 'nature' },
  { manx: 'Arragh', english: 'Spring', group: 'nature' },
  { manx: 'Sourey', english: 'Summer', group: 'nature' },
  { manx: 'Fouyir', english: 'Autumn', group: 'nature' },
  { manx: 'Fliaghey', english: 'Rain', group: 'nature' },
  { manx: 'Sniaghtey', english: 'Snow', group: 'nature' },
  { manx: 'Geay', english: 'Wind', group: 'nature' },
  { manx: 'Grian', english: 'Sun', group: 'nature' },
  { manx: 'Eayst', english: 'Moon', group: 'nature' },
  { manx: 'Rollage', english: 'Star', group: 'nature' },
  { manx: 'Mooir', english: 'Sea', group: 'nature' },
  { manx: 'Awin', english: 'River', group: 'nature' },
  { manx: 'Slieau', english: 'Mountain', group: 'nature', note: 'As in Slieau Lewaigue and Slieau Whallian.' },
  { manx: 'Glion', english: 'Glen', group: 'nature' },
  { manx: 'Creg', english: 'Rock', group: 'nature', note: 'As in Creg-ny-Baa on the TT course.' },
  { manx: 'Billey', english: 'Tree', group: 'nature' },
  { manx: 'Blaa', english: 'Flower', group: 'nature' },
  { manx: 'Keyll', english: 'Wood (forest)', group: 'nature' },

  // Animals
  { manx: 'Kayt', english: 'Cat', group: 'animal', note: 'The famous tailless Manx cat is a kayt Manninagh.' },
  { manx: 'Moddey', english: 'Dog', group: 'animal' },
  { manx: 'Cabbyl', english: 'Horse', group: 'animal' },
  { manx: 'Booa', english: 'Cow', group: 'animal' },
  { manx: 'Keyrrey', english: 'Sheep', group: 'animal' },
  { manx: 'Muc', english: 'Pig', group: 'animal' },
  { manx: 'Eeast', english: 'Fish', group: 'animal' },
  { manx: 'Ushag', english: 'Bird', group: 'animal' },
  { manx: 'Fannag', english: 'Crow', group: 'animal' },

  // Home, people and food
  { manx: 'Thie', english: 'House', group: 'everyday' },
  { manx: 'Dorrys', english: 'Door', group: 'everyday' },
  { manx: 'Uinnag', english: 'Window', group: 'everyday' },
  { manx: 'Raad', english: 'Road', group: 'everyday' },
  { manx: 'Balley', english: 'Town (village)', group: 'everyday', note: 'You see it in many place names, like Ballasalla.' },
  { manx: 'Scoill', english: 'School', group: 'everyday' },
  { manx: 'Lioar', english: 'Book', group: 'everyday' },
  { manx: 'Kiaull', english: 'Music', group: 'everyday' },
  { manx: 'Obbyr', english: 'Work', group: 'everyday' },
  { manx: 'Arran', english: 'Bread', group: 'everyday' },
  { manx: 'Bainney', english: 'Milk', group: 'everyday' },
  { manx: 'Ushtey', english: 'Water', group: 'everyday' },
  { manx: 'Graih', english: 'Love', group: 'everyday' },
  { manx: 'Cree', english: 'Heart', group: 'everyday' },
  { manx: 'Shee', english: 'Peace', group: 'everyday' },
  { manx: 'Seihll', english: 'World', group: 'everyday' },

  { manx: 'Moir', english: 'Mother', group: 'people' },
  { manx: 'Ayr', english: 'Father', group: 'people' },
  { manx: 'Mac', english: 'Son', group: 'people' },
  { manx: 'Inneen', english: 'Daughter', group: 'people' },
  { manx: 'Braar', english: 'Brother', group: 'people' },
  { manx: 'Shuyr', english: 'Sister', group: 'people' },
  { manx: 'Dooinney', english: 'Man', group: 'people' },
  { manx: 'Ben', english: 'Woman', group: 'people' },
  { manx: 'Paitchey', english: 'Child', group: 'people' },

  // Body
  { manx: 'Kione', english: 'Head', group: 'body' },
  { manx: 'Laue', english: 'Hand', group: 'body' },
  { manx: 'Cass', english: 'Foot', group: 'body' },
  { manx: 'Sooill', english: 'Eye', group: 'body' },
  { manx: 'Cleaysh', english: 'Ear', group: 'body' },
  { manx: 'Beeal', english: 'Mouth', group: 'body' },
];

// Special days get a fitting word (month-day → Manx).
export const SPECIAL: Record<string, string> = {
  '12-24': 'Nollick Ghennal',
  '12-25': 'Nollick Ghennal',
  '01-01': 'Blein Vie Noa',
  '07-05': 'Ellan Vannin', // Tynwald Day
};
