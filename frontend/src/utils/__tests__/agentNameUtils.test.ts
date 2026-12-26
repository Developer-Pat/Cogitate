import { describe, it, expect } from 'vitest'
import { getInstanceNumber } from '../agentNameUtils'

describe('getInstanceNumber', () => {
  it('reads the clone marker off an instance name', () => {
    expect(getInstanceNumber('Bob-2')).toBe(2)
    expect(getInstanceNumber('Bob-3')).toBe(3)
    expect(getInstanceNumber('Deep Researcher-12')).toBe(12)
  })

  it('is null for a base character', () => {
    expect(getInstanceNumber('Bob')).toBeNull()
    expect(getInstanceNumber('Bob-1')).toBeNull() // the marker starts at 2
    expect(getInstanceNumber('Bob 2')).toBeNull()
  })

  it('does not read a long numeric suffix as an instance marker', () => {
    expect(getInstanceNumber('Bot-2024')).toBeNull()
  })
})
