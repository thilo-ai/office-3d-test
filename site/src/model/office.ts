import data from './office.json'

type Box = [west: number, east: number, north: number, south: number]
export type RoomKey = 'whole' | 'big' | 'kitchen' | 'small' | 'three' | 'meeting'
export type Room = { key: RoomKey; name: string; box: Box; from: [number, number, number]; area: number }

/** Written by office/web.py from the same sizes as the model. Metres, x to the east and y to the south. */
export const office = data as unknown as {
  rooms: Room[]
  walls: Box[]
  windows: Box[]
  ceiling: number
  light: number
}
