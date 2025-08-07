#!/usr/bin/env python
# Luca Pinello 2020
# Refactored by Jules 2024
import os
import pigpio
import sqlite3
from sqlite3 import Error
import numpy as np
import time

_ROOT = os.path.abspath(os.path.dirname(__file__))

# Constants
MIN_FAN_LEVEL = 2
FAN_PINS = [26, 19, 13, 6]
PWM_PIN = 12
PWM_FQ = 60

class Roaster:
    def __init__(self, db_file='roaster.db'):
        self.db_path = os.path.join(_ROOT, db_file)
        self.conn = self._create_connection()
        self._initialize_db()

        self.pi = pigpio.pi()
        if not self.pi.connected:
            raise RuntimeError("Could not connect to pigpio daemon.")

        self.name, self.heat_level, self.fan_level = self._load_state()
        self.update_gpio()

    def _create_connection(self):
        """Create a database connection to the SQLite database."""
        try:
            conn = sqlite3.connect(self.db_path)
            return conn
        except Error as e:
            print(e)
            return None

    def _initialize_db(self):
        """Initialize the database and create the roasters table if it doesn't exist."""
        if self.conn is None:
            raise RuntimeError("Database connection is not available.")

        create_roasters_table_sql = """ CREATE TABLE IF NOT EXISTS roasters (
                                            id integer PRIMARY KEY,
                                            name text NOT NULL,
                                            heat_level integer NOT NULL,
                                            fan_level integer NOT NULL
                                        ); """
        try:
            c = self.conn.cursor()
            c.execute(create_roasters_table_sql)
        except Error as e:
            print(e)

    def _load_state(self):
        """Load the roaster's state from the database or create a default one."""
        cur = self.conn.cursor()
        cur.execute("SELECT name, heat_level, fan_level FROM roasters")
        row = cur.fetchone()
        if row:
            return row
        else:
            # Create a default state if none exists
            default_roaster = ('Beast', 0, 0)
            sql = ''' INSERT INTO roasters(name,heat_level,fan_level) VALUES(?,?,?) '''
            cur.execute(sql, default_roaster)
            self.conn.commit()
            return default_roaster

    def _update_state_in_db(self):
        """Update the roaster's state in the database."""
        sql = ''' UPDATE roasters SET heat_level = ?, fan_level = ? WHERE name = ?'''
        cur = self.conn.cursor()
        cur.execute(sql, (self.heat_level, self.fan_level, self.name))
        self.conn.commit()

    def update_gpio(self):
        """Update GPIO pins based on the current heat and fan levels."""

        # Safety check: if fan is too low, cut the heat.
        if self.fan_level < MIN_FAN_LEVEL:
            self.heat_level = 0
            print('Fan speed is below minimum, setting heat to 0 for safety.')

        print(f'Updating GPIO: Heat={self.heat_level}, Fan={self.fan_level}')

        # Set heat via PWM
        self.pi.set_PWM_range(PWM_PIN, 100)
        self.pi.set_PWM_frequency(PWM_PIN, PWM_FQ)
        self.pi.set_PWM_dutycycle(PWM_PIN, self.heat_level)

        # Set fan speed via binary pins
        fan_binary = np.binary_repr(15 - self.fan_level, width=4)
        for i, bit in enumerate(fan_binary):
            self.pi.write(FAN_PINS[i], int(bit))

    def set_fan_level(self, level: int):
        """Set the fan level."""
        if not 0 <= level <= 15:
            raise ValueError("Fan level must be between 0 and 15.")

        self.fan_level = level
        self._update_state_in_db()
        self.update_gpio()
        return self.get_status()

    def set_heat_level(self, level: int):
        """Set the heat level."""
        if self.fan_level < MIN_FAN_LEVEL:
            raise PermissionError(f'Cannot set heat when fan is below minimum level of {MIN_FAN_LEVEL}.')

        if not 0 <= level <= 100:
            raise ValueError("Heat level must be between 0 and 100.")

        self.heat_level = level
        self._update_state_in_db()
        self.update_gpio()
        return self.get_status()

    def set_heat_and_fan_levels(self, heat_level: int, fan_level: int):
        """Set both heat and fan levels."""
        self.set_fan_level(fan_level)
        # Re-check fan level before setting heat, as it might have been adjusted
        if self.fan_level >= MIN_FAN_LEVEL:
            self.set_heat_level(heat_level)
        return self.get_status()

    def get_status(self):
        """Return the current status of the roaster."""
        return {'name': self.name, 'heat_level': self.heat_level, 'fan_level': self.fan_level}

    def cool(self):
        """Set fan to max and heat to 0 for cooling."""
        self.heat_level = 0
        self.fan_level = 15
        self._update_state_in_db()
        self.update_gpio()
        return self.get_status()

    def stop(self):
        """Stop all roaster operations: heat and fan off."""
        self.heat_level = 0
        self.fan_level = 0
        self._update_state_in_db()
        self.update_gpio()
        return self.get_status()

    def close(self):
        """Cleanly close connections."""
        print("Stopping roaster and cleaning up GPIO.")
        self.stop()
        self.pi.stop()
        if self.conn:
            self.conn.close()

if __name__ == '__main__':
    # This is an example of how to use the Roaster class.
    # This part can be used for testing or a simple CLI.
    print("Initializing Roaster...")
    try:
        roaster = Roaster(db_file='roaster.db')
        print("Roaster Initialized.")
        print("Current Status:", roaster.get_status())

        # Example Usage:
        # print("Setting fan to 5...")
        # roaster.set_fan_level(5)
        # print("Current Status:", roaster.get_status())
        #
        # print("Setting heat to 50...")
        # roaster.set_heat_level(50)
        # print("Current Status:", roaster.get_status())

    except RuntimeError as e:
        print(f"Error: {e}")
    except Exception as e:
        print(f"An unexpected error occurred: {e}")
    finally:
        if 'roaster' in locals() and roaster:
            roaster.close()
        print("Roaster script finished.")
