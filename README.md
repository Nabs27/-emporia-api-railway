# API Emporia Vue pour Railway

API Python Flask pour récupérer les données Emporia Vue avec pyemvue 0.18.9.

## 🚀 Déploiement sur Railway

### 1. Créer un compte Railway
- Allez sur [railway.app](https://railway.app)
- Connectez-vous avec GitHub

### 2. Déployer l'API
- Cliquez sur "New Project"
- Sélectionnez "Deploy from GitHub repo"
- Choisissez ce repository
- Railway détectera automatiquement que c'est une app Python

### 3. Configurer les variables d'environnement
Dans Railway Dashboard > Variables :
```
EMPORIA_USERNAME=n.gafsi@hotmail.com
EMPORIA_PASSWORD=Emp@233730
```

### 4. Obtenir l'URL de l'API
- Railway générera une URL comme : `https://your-app-name.railway.app`
- Copiez cette URL

### 5. Mettre à jour l'app frontend
Dans `src/utils/api.ts`, remplacez l'URL par celle de Railway :
```typescript
const baseUrl = process.env.NODE_ENV === 'production' 
  ? 'https://your-app-name.railway.app' 
  : 'http://localhost:5000';
```

## 📊 Endpoints disponibles

- `GET /` - Page d'accueil
- `GET /api/health` - Health check
- `GET /api/energy/live` - Consommation en temps réel
- `POST /api/energy/custom` - Données personnalisées
- `GET /api/energy/standard` - Données standard
- `GET /api/energy/<scale>` - Données par échelle

## 🔧 Développement local

```bash
cd railway-api
pip install -r requirements.txt
python app.py
```

L'API sera disponible sur `http://localhost:5000` 