# Beast Roaster Control - Refactored

This project is a refactored version of the original Beast Roaster Control scripts. The control logic has been consolidated into a modern Python application with a web API for easier integration and control.

## Installation

1.  **Clone the repository:**
    ```bash
    git clone <repository_url>
    cd <repository_directory>
    ```

2.  **Install dependencies:**
    It is recommended to use a Python virtual environment.
    ```bash
    python -m venv venv
    source venv/bin/activate
    pip install -r requirements.txt
    ```

    On a Raspberry Pi, you will also need to have the `pigpio` daemon running.
    ```bash
    sudo systemctl start pigpiod
    ```

## Running the Application

To start the roaster control server, run the `run.py` script from the root directory:

```bash
python run.py
```

The server will start on `http://0.0.0.0:5000`.

## API Usage

You can control the roaster by sending HTTP requests to the API endpoints. Here are some examples using `curl`.

### Get Status
Check the current heat and fan levels.

```bash
curl http://localhost:5000/api/status
```
**Example Response:**
```json
{
  "fan_level": 0,
  "heat_level": 0,
  "name": "Beast"
}
```

### Set Fan Level
Set the fan level (0-15).

```bash
curl -X POST -H "Content-Type: application/json" -d '{"level": 5}' http://localhost:5000/api/fan
```
**Example Response:**
```json
{
  "fan_level": 5,
  "heat_level": 0,
  "name": "Beast"
}
```

### Set Heat Level
Set the heat level (0-100). Note that the fan must be running at a minimum level (default: 2) for the heat to be enabled.

```bash
curl -X POST -H "Content-Type: application/json" -d '{"level": 75}' http://localhost:5000/api/heat
```
**Example Response:**
```json
{
  "fan_level": 5,
  "heat_level": 75,
  "name": "Beast"
}
```

### Cool Down
Sets fan to maximum (15) and heat to 0.

```bash
curl -X POST http://localhost:5000/api/cool
```

### Stop
Sets both fan and heat to 0.

```bash
curl -X POST http://localhost:5000/api/stop
```

## Artisan Integration

You can configure Artisan to control the roaster via this API. In Artisan, under `Config > Events`, you can create buttons or sliders that trigger actions. For the action, select `External Program`.

You can use `curl` commands to interact with the API. For example, to create a slider for heat control, you can use a command like this:

`curl -X POST -H "Content-Type: application/json" -d '{"level": %s}' http://localhost:5000/api/heat`

Artisan will substitute `%s` with the value from the slider.
