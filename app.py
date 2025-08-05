from flask import Flask, jsonify, request
from flask_cors import CORS
import os
import json
from datetime import datetime, timezone
import pyemvue
from pyemvue.enums import Scale, Unit

app = Flask(__name__)
CORS(app)

# Configuration Emporia
EMPORIA_USERNAME = os.environ.get('EMPORIA_USERNAME', 'n.gafsi@hotmail.com')
EMPORIA_PASSWORD = os.environ.get('EMPORIA_PASSWORD', 'Emp@233730')

vue = None

def initialize_vue():
    global vue
    if vue is None:
        try:
            vue = pyemvue.PyEmVue()
            vue.login(username=EMPORIA_USERNAME, password=EMPORIA_PASSWORD)
            print("✅ Connexion PyEmVue réussie")
            return True
        except Exception as e:
            print(f"❌ Erreur connexion PyEmVue: {e}")
            return False
    return True

def get_device_by_name(device_name):
    """Récupérer un appareil par son nom"""
    if not initialize_vue():
        return None
    
    try:
        devices = vue.get_devices()
        target_device = next((d for d in devices if d.device_name == device_name), None)
        return target_device
    except Exception as e:
        print(f"❌ Erreur récupération appareil {device_name}: {e}")
        return None

@app.route('/')
def home():
    return jsonify({"message": "API Emporia Vue", "status": "OK"})

@app.route('/api/health')
def health():
    return jsonify({
        "status": "OK",
        "timestamp": datetime.now().isoformat(),
        "pyemvue_version": "0.18.9"
    })

@app.route('/api/energy/live', methods=['GET'])
def get_live_energy():
    """Récupérer la consommation en temps réel"""
    try:
        if not initialize_vue():
            return jsonify({"error": "Erreur connexion PyEmVue"}), 500
        
        target_device = get_device_by_name("Lord")
        if not target_device:
            return jsonify({"error": "Appareil Lord non trouvé"}), 404
        
        usage_data = vue.get_device_list_usage(
            deviceGids=[target_device.device_gid],
            instant=datetime.now(timezone.utc),
            scale=Scale.SECOND.value,
            unit=Unit.KWH.value
        )
        
        if target_device.device_gid in usage_data:
            total_usage = 0
            for channel in usage_data[target_device.device_gid].channels.values():
                if channel.usage is not None:
                    total_usage += channel.usage * 3600  # Convertir en watts
            return jsonify({"live": total_usage})
        
        return jsonify({"live": 0})
    
    except Exception as e:
        print(f"❌ Erreur données live: {e}")
        return jsonify({"error": str(e)}), 500

@app.route('/api/energy/custom', methods=['POST'])
def get_custom_energy():
    """Récupérer les données d'énergie personnalisées"""
    try:
        if not initialize_vue():
            return jsonify({"error": "Erreur connexion PyEmVue"}), 500
        
        data = request.json
        start_time_str = data.get('start_time')
        end_time_str = data.get('end_time')
        scale = data.get('scale', 'HOUR').upper()
        
        if not start_time_str or not end_time_str:
            return jsonify({"error": "Paramètres manquants"}), 400
        
        start_time = datetime.strptime(start_time_str, "%Y-%m-%d %H:%M:%S").replace(tzinfo=timezone.utc)
        end_time = datetime.strptime(end_time_str, "%Y-%m-%d %H:%M:%S").replace(tzinfo=timezone.utc)
        
        target_device = get_device_by_name("Lord")
        if not target_device:
            return jsonify({"error": "Appareil Lord non trouvé"}), 404
        
        usage_over_time, start_time = vue.get_chart_usage(
            channel=target_device.channels[0],
            start=start_time,
            end=end_time,
            scale=Scale[scale].value,
            unit=Unit.KWH.value
        )
        
        # Ajuster les valeurs selon l'échelle
        if scale == 'SECOND':
            usage_over_time = [value * 3600 if value is not None else 0 for value in usage_over_time]
        elif scale == 'MINUTE':
            usage_over_time = [value * 60 if value is not None else 0 for value in usage_over_time]
        
        return jsonify({
            "start_time": start_time.isoformat() if start_time else None,
            "usage": usage_over_time
        })
    
    except Exception as e:
        print(f"❌ Erreur données personnalisées: {e}")
        return jsonify({"error": str(e)}), 500

@app.route('/api/energy/standard', methods=['GET'])
def get_standard_energy():
    """Récupérer les consommations standard"""
    try:
        if not initialize_vue():
            return jsonify({"error": "Erreur connexion PyEmVue"}), 500
        
        requested_scale = request.args.get('scale', 'ALL').upper()
        target_device = get_device_by_name("Lord")
        
        if not target_device:
            return jsonify({"error": "Appareil Lord non trouvé"}), 404
        
        scales = {
            'SECOND': Scale.SECOND,
            'MINUTE': Scale.MINUTE,
            'HOUR': Scale.HOUR,
            'DAY': Scale.DAY,
            'MONTH': Scale.MONTH,
            'YEAR': Scale.YEAR
        }
        
        energy_data = {}
        
        if requested_scale == 'ALL':
            for scale_name, scale_enum in scales.items():
                usage_data = vue.get_device_list_usage(
                    deviceGids=[target_device.device_gid],
                    instant=datetime.now(timezone.utc),
                    scale=scale_enum.value,
                    unit=Unit.KWH.value
                )
                energy_data[scale_name] = {
                    channel_num: channel.usage 
                    for channel_num, channel in usage_data[target_device.device_gid].channels.items()
                    if channel.usage is not None
                }
        elif requested_scale in scales:
            usage_data = vue.get_device_list_usage(
                deviceGids=[target_device.device_gid],
                instant=datetime.now(timezone.utc),
                scale=scales[requested_scale].value,
                unit=Unit.KWH.value
            )
            energy_data[requested_scale] = {
                channel_num: channel.usage 
                for channel_num, channel in usage_data[target_device.device_gid].channels.items()
                if channel.usage is not None
            }
        
        return jsonify({"energy_data": energy_data})
    
    except Exception as e:
        print(f"❌ Erreur données standard: {e}")
        return jsonify({"error": str(e)}), 500

@app.route('/api/energy/<scale>', methods=['GET'])
def get_energy_by_scale(scale):
    """Récupérer les données par échelle"""
    try:
        if not initialize_vue():
            return jsonify({"error": "Erreur connexion PyEmVue"}), 500
        
        target_device = get_device_by_name("Lord")
        if not target_device:
            return jsonify({"error": "Appareil Lord non trouvé"}), 404
        
        try:
            scale_enum = Scale[scale.upper()]
        except KeyError:
            return jsonify({"error": f"Échelle invalide: {scale}"}), 400
        
        instant = datetime.now(timezone.utc)
        usage_data = vue.get_device_list_usage(
            deviceGids=[target_device.device_gid],
            instant=instant,
            scale=scale_enum.value,
            unit=Unit.KWH.value
        )
        
        total_usage = 0
        if target_device.device_gid in usage_data:
            for channel in usage_data[target_device.device_gid].channels.values():
                if channel.usage is not None:
                    usage = channel.usage
                    if scale_enum == Scale.SECOND:
                        total_usage = usage * 3600
                    elif scale_enum == Scale.MINUTE:
                        total_usage = usage * 60
                    else:
                        total_usage = usage
        
        return jsonify({
            "energy_data": {
                "scale": scale.upper(),
                "total_usage": round(total_usage, 3),
                "unit": "kW",
                "timestamp": instant.isoformat()
            }
        })
    
    except Exception as e:
        print(f"❌ Erreur GET scale: {e}")
        return jsonify({"error": str(e)}), 500

if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5000))
    app.run(host='0.0.0.0', port=port, debug=False) 