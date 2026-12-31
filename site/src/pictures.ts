import type { RoomKey } from './model/office'

const files = import.meta.glob<string>('./pictures/*.jpg', { eager: true, query: '?url', import: 'default' })
const file = (name: string, width: number) => files[`./pictures/${name}-${width}.jpg`]

export type Picture = { small: string; large: string; text: string }
const picture = (name: string, text: string): Picture => ({ small: file(name, 800), large: file(name, 1600), text })

export const above = picture('office-from-above', 'The whole office from above, without its ceiling')
export const carpet = picture('floor-carpet', 'The big office with a grey carpet')
export const oak = picture('floor-oak', 'The big office with the oak floor')

export const rooms: { key: RoomKey; about: string; pictures: Picture[] }[] = [
  {
    key: 'big',
    about: 'Six desks that move up and down, in two rows, face to face.',
    pictures: [
      picture('big-office-1', 'The big office, looking to the terrace'),
      picture('big-office-2', 'The big office, looking to the kitchen behind the glass wall'),
    ],
  },
  {
    key: 'kitchen',
    about: 'A bar table for four, behind a glass wall with a sliding door.',
    pictures: [
      picture('kitchen-1', 'The bar table, with the glass wall and the desks behind it'),
      picture('kitchen-2', 'The kitchen part, seen from the hallway'),
    ],
  },
  {
    key: 'small',
    about: 'Two desks face to face, with a door to the terrace.',
    pictures: [
      picture('small-office-1', 'The small office, looking to the terrace door'),
      picture('small-office-2', 'The small office, looking away from the terrace'),
    ],
  },
  {
    key: 'three',
    about: 'Three large desks at the end of the hallway.',
    pictures: [
      picture('office-for-three-1', 'The office for three, looking to the window'),
      picture('office-for-three-2', 'The office for three, looking to the door'),
    ],
  },
  {
    key: 'meeting',
    about: 'One table for eight, and a TV on a wall of oak slats.',
    pictures: [
      picture('meeting-room-1', 'The meeting room, looking to the TV and the oak slats'),
      picture('meeting-room-2', 'The meeting room, looking to the window'),
    ],
  },
]
