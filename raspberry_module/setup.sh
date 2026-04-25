#!/bin/bash

# ==============================================================================
# Smart Agriculture System - Raspberry Pi Setup Script
# ==============================================================================
# This script installs all required system and Python dependencies needed
# to run the sensor node on a fresh Raspberry Pi.
# ==============================================================================

echo "========================================"
echo "Starting Raspberry Pi Environment Setup..."
echo "========================================"

# 1. Update system packages
echo -e "\n[1/4] Updating system packages..."
sudo apt-get update -y
sudo apt-get upgrade -y

# 2. Install required system dependencies
echo -e "\n[2/4] Installing system dependencies (I2C, Python tools)..."
sudo apt-get install -y python3-pip python3-smbus i2c-tools python3-dev libgpiod2

# 3. Install Python libraries
# Using --break-system-packages flag for newer Debian versions on Pi if needed, 
# but usually standard pip install is fine on older OS. We will use standard first.
echo -e "\n[3/4] Installing Python dependencies via pip..."
pip3 install firebase-admin \
             adafruit-circuitpython-dht \
             adafruit-circuitpython-ads1x15 \
             smbus2 \
             pyserial \
             requests \
             RPi.GPIO \
             adafruit-blinka

# 4. Final Configurations & Instructions
echo -e "\n[4/4] Installation Complete!"
echo "========================================"
echo "IMPORTANT NEXT STEPS:"
echo "========================================"
echo "1. ENABLE HARDWARE INTERFACES:"
echo "   Run 'sudo raspi-config' -> Interface Options"
echo "   Make sure to ENABLE 'I2C' and 'SPI' and 'Serial'."
echo ""
echo "2. FIREBASE CREDENTIALS:"
echo "   You MUST securely transfer your 'serviceAccountKey.json' to this folder"
echo "   on the Raspberry Pi."
echo ""
echo "3. RUN THE SCRIPT:"
echo "   Once credentials are in place and interfaces enabled, run:"
echo "   python3 all_sensors_script_new.py"
echo "========================================"
