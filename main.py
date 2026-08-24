from kivy.app import App
from kivy.lang import Builder
from kivy.uix.screenmanager import ScreenManager, Screen
from kivy.properties import StringProperty, NumericProperty, BooleanProperty, ListProperty, ObjectProperty
from kivy.clock import Clock
from kivy.metrics import dp
from kivy.storage.jsonstore import JsonStore
from kivy.utils import platform
from plyer import gps
import os
import json
import random
import time
from math import radians, sin, cos, sqrt, atan2
from datetime import datetime

if platform == 'android':
    from android.permissions import request_permissions, Permission
    request_permissions([
        Permission.ACCESS_FINE_LOCATION,
        Permission.ACCESS_COARSE_LOCATION,
        Permission.FOREGROUND_SERVICE
    ])

DATA_FILE = 'users.json'
DAILY_GOAL_KM = 4.0
MAX_DAILY_POINTS = 25

def calcular_pontos(distancia_km):
    if distancia_km >= DAILY_GOAL_KM:
        return MAX_DAILY_POINTS
    if distancia_km >= 2.0:
        return 10
    if distancia_km <= 0:
        return 0
    return int((distancia_km / 2.0) * 10)

REWARDS = {
    '1': {'name': 'Credito SPTrans - R$5', 'cost': 50},
    '2': {'name': 'Credito SPTrans - R$10', 'cost': 100},
    '3': {'name': 'Vale Cinema', 'cost': 300},
    '4': {'name': 'Mochila Esportiva', 'cost': 800},
}

def haversine(lat1, lon1, lat2, lon2):
    R = 6371.0
    dlat = radians(lat2 - lat1)
    dlon = radians(lon2 - lon1)
    a = sin(dlat/2)**2 + cos(radians(lat1)) * cos(radians(lat2)) * sin(dlon/2)**2
    return R * 2 * atan2(sqrt(a), sqrt(1-a))

def validar_cpf(cpf):
    cpf = cpf.replace('.', '').replace('-', '')
    if len(cpf) != 11 or cpf == cpf[0] * 11:
        return False
    soma = sum(int(cpf[i]) * (10-i) for i in range(9))
    resto = (soma * 10) % 11
    if resto == 10: resto = 0
    if resto != int(cpf[9]): return False
    soma = sum(int(cpf[i]) * (11-i) for i in range(10))
    resto = (soma * 10) % 11
    if resto == 10: resto = 0
    return resto == int(cpf[10])

class DataManager:
    def __init__(self):
        self.store = JsonStore(DATA_FILE)
        if not self.store.exists('users'):
            self.store.put('users', data=[])
    
    def get_users(self):
        return self.store.get('users')['data']
    
    def save_users(self, users):
        self.store.put('users', data=users)
    
    def find_by_email(self, email):
        for u in self.get_users():
            if u['email'] == email:
                return u
        return None
    
    def find_by_id(self, user_id):
        for u in self.get_users():
            if u['id'] == user_id:
                return u
        return None
    
    def add_user(self, user):
        users = self.get_users()
        users.append(user)
        self.save_users(users)
    
    def update_user(self, user_id, updates):
        users = self.get_users()
        for u in users:
            if u['id'] == user_id:
                u.update(updates)
                break
        self.save_users(users)
    
    def delete_user(self, user_id):
        users = [u for u in self.get_users() if u['id'] != user_id]
        self.save_users(users)

class GPSService:
    def __init__(self, callback):
        self.callback = callback
        self.last_location = None
        self.total_distance = 0.0
        self.tracking = False
    
    def start(self):
        if self.tracking:
            return
        self.tracking = True
        try:
            gps.configure(on_location=self.on_location, on_status=self.on_status)
            gps.start(minTime=5000, minDistance=5)
        except:
            pass
    
    def stop(self):
        self.tracking = False
        try:
            gps.stop()
        except:
            pass
        self.last_location = None
    
    def on_location(self, **kwargs):
        lat, lon = kwargs.get('lat'), kwargs.get('lon')
        if lat is None or lon is None:
            return
        current = (lat, lon)
        if self.last_location:
            dist = haversine(self.last_location[0], self.last_location[1], lat, lon)
            self.total_distance += dist
            self.callback(dist, self.total_distance)
        self.last_location = current
    
    def on_status(self, stype, status):
        pass
    
    def get_points_earned(self):
        return calcular_pontos(self.total_distance)

class LoginScreen(Screen):
    email = StringProperty('')
    password = StringProperty('')
    error = StringProperty('')
    
    def do_login(self):
        self.error = ''
        dm = App.get_running_app().data_manager
        user = dm.find_by_email(self.email)
        if user and user['senha'] == self.password:
            App.get_running_app().current_user = user
            self.manager.current = 'home'
        else:
            self.error = 'Email ou senha incorretos!'
    
    def go_register(self):
        self.manager.current = 'register'

class RegisterScreen(Screen):
    nome = StringProperty('')
    email = StringProperty('')
    senha = StringProperty('')
    cpf = StringProperty('')
    error = StringProperty('')
    
    def do_register(self):
        self.error = ''
        if not all([self.nome, self.email, self.senha, self.cpf]):
            self.error = 'Preencha todos os campos!'
            return
        if not validar_cpf(self.cpf):
            self.error = 'CPF inválido!'
            return
        dm = App.get_running_app().data_manager
        if dm.find_by_email(self.email):
            self.error = 'Email já cadastrado!'
            return
        cpf_limpo = self.cpf.replace('.', '').replace('-', '')
        for u in dm.get_users():
            if u['cpf'] == cpf_limpo:
                self.error = 'CPF já cadastrado!'
                return
        user = {
            'id': f'USR_{random.randint(10000, 99999)}',
            'nome': self.nome,
            'email': self.email,
            'senha': self.senha,
            'cpf': cpf_limpo,
            'saldo': 0.0,
            'pontos': 0,
            'total_km': 0.0
        }
        dm.add_user(user)
        App.get_running_app().current_user = user
        self.manager.current = 'home'

class HomeScreen(Screen):
    user_name = StringProperty('')
    user_points = NumericProperty(0)
    user_saldo = NumericProperty(0)
    total_km = NumericProperty(0)
    tracking = BooleanProperty(False)
    current_km = NumericProperty(0)
    session_points = NumericProperty(0)
    
    def on_enter(self):
        self.update_user_info()
        self.gps_service = App.get_running_app().gps_service
        self.gps_service.callback = self.on_gps_update
    
    def update_user_info(self):
        user = App.get_running_app().current_user
        if user:
            self.user_name = user['nome'].split()[0]
            self.user_points = user['pontos']
            self.user_saldo = user['saldo']
            self.total_km = user.get('total_km', 0)
    
    def on_gps_update(self, dist, total):
        self.current_km = total
        self.session_points = calcular_pontos(total)
    
    def toggle_tracking(self):
        if not self.tracking:
            self.gps_service.start()
            self.tracking = True
        else:
            self.gps_service.stop()
            self.save_walk_points()
            self.tracking = False
            self.current_km = 0
            self.session_points = 0
    
    def save_walk_points(self):
        earned = self.gps_service.get_points_earned()
        if earned > 0:
            user = App.get_running_app().current_user
            dm = App.get_running_app().data_manager
            new_pontos = user['pontos'] + earned
            new_total_km = user.get('total_km', 0) + self.gps_service.total_distance
            dm.update_user(user['id'], {'pontos': new_pontos, 'total_km': new_total_km})
            user['pontos'] = new_pontos
            user['total_km'] = new_total_km
            self.update_user_info()
    
    def go_rewards(self):
        self.manager.current = 'rewards'
    
    def go_profile(self):
        self.manager.current = 'profile'
    
    def logout(self):
        if self.tracking:
            self.toggle_tracking()
        App.get_running_app().current_user = None
        self.manager.current = 'login'

class RewardsScreen(Screen):
    user_points = NumericProperty(0)
    
    def on_enter(self):
        user = App.get_running_app().current_user
        if user:
            self.user_points = user['pontos']
    
    def redeem(self, reward_id):
        reward = REWARDS.get(reward_id)
        if not reward:
            return
        user = App.get_running_app().current_user
        dm = App.get_running_app().data_manager
        if user['pontos'] >= reward['cost']:
            new_pontos = user['pontos'] - reward['cost']
            dm.update_user(user['id'], {'pontos': new_pontos})
            user['pontos'] = new_pontos
            self.user_points = new_pontos
            self.show_popup(f"'{reward['name']}' resgatado!")
        else:
            self.show_popup('Pontos insuficientes!')
    
    def show_popup(self, msg):
        from kivy.uix.popup import Popup
        from kivy.uix.label import Label
        Popup(title='Resgate', content=Label(text=msg), size_hint=(0.8, 0.3)).open()
    
    def go_back(self):
        self.manager.current = 'home'

class ProfileScreen(Screen):
    user_name = StringProperty('')
    user_email = StringProperty('')
    user_id = StringProperty('')
    user_cpf = StringProperty('')
    total_km = NumericProperty(0)
    
    def on_enter(self):
        user = App.get_running_app().current_user
        if user:
            self.user_name = user['nome']
            self.user_email = user['email']
            self.user_id = user['id']
            self.user_cpf = user['cpf']
            self.total_km = user.get('total_km', 0)
    
    def go_back(self):
        self.manager.current = 'home'

class SoulUPApp(App):
    current_user = ObjectProperty(None, allownone=True)
    data_manager = ObjectProperty(None)
    gps_service = ObjectProperty(None)
    
    def build(self):
        self.data_manager = DataManager()
        self.gps_service = GPSService(self.on_gps_update)
        self.current_user = None
        return Builder.load_string(KV)
    
    def on_gps_update(self, dist, total):
        pass
    
    def on_pause(self):
        if self.gps_service and self.gps_service.tracking:
            self.gps_service.stop()
        return True
    
    def on_resume(self):
        pass

KV = '''
ScreenManager:
    LoginScreen:
    RegisterScreen:
    HomeScreen:
    RewardsScreen:
    ProfileScreen:

<LoginScreen>:
    name: 'login'
    BoxLayout:
        orientation: 'vertical'
        padding: dp(20)
        spacing: dp(15)
        Label:
            text: 'SoulUP'
            font_size: dp(32)
            bold: True
            size_hint_y: None
            height: dp(60)
        Label:
            text: 'Login'
            font_size: dp(24)
            size_hint_y: None
            height: dp(40)
        TextInput:
            hint_text: 'Email'
            text: root.email
            on_text: root.email = self.text
            multiline: False
            size_hint_y: None
            height: dp(50)
        TextInput:
            hint_text: 'Senha'
            text: root.password
            on_text: root.password = self.text
            password: True
            multiline: False
            size_hint_y: None
            height: dp(50)
        Label:
            text: root.error
            color: 1, 0, 0, 1
            size_hint_y: None
            height: dp(30)
        Button:
            text: 'Entrar'
            size_hint_y: None
            height: dp(50)
            on_press: root.do_login()
        Button:
            text: 'Cadastrar'
            size_hint_y: None
            height: dp(50)
            background_color: 0.2, 0.6, 1, 1
            on_press: root.go_register()

<RegisterScreen>:
    name: 'register'
    BoxLayout:
        orientation: 'vertical'
        padding: dp(20)
        spacing: dp(10)
        Label:
            text: 'Cadastrar'
            font_size: dp(28)
            bold: True
            size_hint_y: None
            height: dp(50)
        ScrollView:
            BoxLayout:
                orientation: 'vertical'
                spacing: dp(10)
                size_hint_y: None
                height: self.minimum_height
                TextInput:
                    hint_text: 'Nome completo'
                    text: root.nome
                    on_text: root.nome = self.text
                    multiline: False
                    size_hint_y: None
                    height: dp(50)
                TextInput:
                    hint_text: 'Email'
                    text: root.email
                    on_text: root.email = self.text
                    multiline: False
                    size_hint_y: None
                    height: dp(50)
                TextInput:
                    hint_text: 'Senha'
                    text: root.senha
                    on_text: root.senha = self.text
                    password: True
                    multiline: False
                    size_hint_y: None
                    height: dp(50)
                TextInput:
                    hint_text: 'CPF'
                    text: root.cpf
                    on_text: root.cpf = self.text
                    multiline: False
                    size_hint_y: None
                    height: dp(50)
        Label:
            text: root.error
            color: 1, 0, 0, 1
            size_hint_y: None
            height: dp(30)
        Button:
            text: 'Cadastrar'
            size_hint_y: None
            height: dp(50)
            on_press: root.do_register()
        Button:
            text: 'Voltar'
            size_hint_y: None
            height: dp(50)
            background_color: 0.5, 0.5, 0.5, 1
            on_press: app.root.current = 'login'

<HomeScreen>:
    name: 'home'
    BoxLayout:
        orientation: 'vertical'
        padding: dp(20)
        spacing: dp(15)
        BoxLayout:
            size_hint_y: None
            height: dp(50)
            Label:
                text: f'Bem-vindo, {root.user_name}!'
                font_size: dp(22)
                bold: True
            Button:
                text: 'Perfil'
                size_hint_x: None
                width: dp(100)
                on_press: root.go_profile()
        BoxLayout:
            orientation: 'vertical'
            spacing: dp(10)
            padding: dp(15)
            canvas.before:
                Color:
                    rgba: 0.1, 0.2, 0.3, 1
                RoundedRectangle:
                    pos: self.pos
                    size: self.size
                    radius: [dp(10)]
            Label:
                text: f'Pontos: {root.user_points}'
                font_size: dp(28)
                bold: True
            Label:
                text: f'Saldo: R$ {root.user_saldo:.2f}'
                font_size: dp(20)
            Label:
                text: f'Total caminhado: {root.total_km:.2f} km'
                font_size: dp(18)
        BoxLayout:
            orientation: 'vertical'
            spacing: dp(10)
            padding: dp(15)
            canvas.before:
                Color:
                    rgba: (0.2, 0.4, 0.2, 1) if root.tracking else (0.3, 0.3, 0.3, 1)
                RoundedRectangle:
                    pos: self.pos
                    size: self.size
                    radius: [dp(10)]
            Label:
                text: 'Caminhada Atual' if root.tracking else 'Pronto para caminhar'
                font_size: dp(20)
                bold: True
            Label:
                text: f'{root.current_km:.3f} km'
                font_size: dp(36)
                bold: True
            Label:
                text: f'+{root.session_points} pontos'
                font_size: dp(20)
                color: 0, 1, 0, 1
            Button:
                text: 'Parar' if root.tracking else 'Iniciar Caminhada'
                size_hint_y: None
                height: dp(55)
                font_size: dp(18)
                background_color: 1, 0.3, 0.3, 1 if root.tracking else 0.2, 0.7, 0.2, 1
                on_press: root.toggle_tracking()
        Button:
            text: 'Resgatar Prêmios'
            size_hint_y: None
            height: dp(55)
            font_size: dp(18)
            background_color: 0.9, 0.6, 0.1, 1
            on_press: root.go_rewards()
        Button:
            text: 'Sair'
            size_hint_y: None
            height: dp(50)
            background_color: 0.5, 0.5, 0.5, 1
            on_press: root.logout()

<RewardsScreen>:
    name: 'rewards'
    BoxLayout:
        orientation: 'vertical'
        padding: dp(20)
        spacing: dp(15)
        BoxLayout:
            size_hint_y: None
            height: dp(50)
            Label:
                text: 'Resgatar Prêmios'
                font_size: dp(26)
                bold: True
            Label:
                text: f'Seus pontos: {root.user_points}'
                font_size: dp(20)
                halign: 'right'
                text_size: self.size
        ScrollView:
            GridLayout:
                cols: 1
                spacing: dp(10)
                size_hint_y: None
                height: self.minimum_height
                BoxLayout:
                    orientation: 'vertical'
                    padding: dp(15)
                    spacing: dp(5)
                    canvas.before:
                        Color:
                            rgba: 0.15, 0.15, 0.2, 1
                        RoundedRectangle:
                            pos: self.pos
                            size: self.size
                            radius: [dp(10)]
                    Label:
                        text: 'Conta de Água'
                        font_size: dp(20)
                        bold: True
                    Label:
                        text: '10.000 pontos'
                        font_size: dp(18)
                        color: 1, 0.8, 0, 1
                    Button:
                        text: 'Resgatar'
                        size_hint_y: None
                        height: dp(40)
                        on_press: root.redeem('1')
                BoxLayout:
                    orientation: 'vertical'
                    padding: dp(15)
                    spacing: dp(5)
                    canvas.before:
                        Color:
                            rgba: 0.15, 0.15, 0.2, 1
                        RoundedRectangle:
                            pos: self.pos
                            size: self.size
                            radius: [dp(10)]
                    Label:
                        text: 'Vale Cinema'
                        font_size: dp(20)
                        bold: True
                    Label:
                        text: '2.000.000 pontos'
                        font_size: dp(18)
                        color: 1, 0.8, 0, 1
                    Button:
                        text: 'Resgatar'
                        size_hint_y: None
                        height: dp(40)
                        on_press: root.redeem('2')
                BoxLayout:
                    orientation: 'vertical'
                    padding: dp(15)
                    spacing: dp(5)
                    canvas.before:
                        Color:
                            rgba: 0.15, 0.15, 0.2, 1
                        RoundedRectangle:
                            pos: self.pos
                            size: self.size
                            radius: [dp(10)]
                    Label:
                        text: 'Mochila Esportiva'
                        font_size: dp(20)
                        bold: True
                    Label:
                        text: '3.000.000 pontos'
                        font_size: dp(18)
                        color: 1, 0.8, 0, 1
                    Button:
                        text: 'Resgatar'
                        size_hint_y: None
                        height: dp(40)
                        on_press: root.redeem('3')
                BoxLayout:
                    orientation: 'vertical'
                    padding: dp(15)
                    spacing: dp(5)
                    canvas.before:
                        Color:
                            rgba: 0.15, 0.15, 0.2, 1
                        RoundedRectangle:
                            pos: self.pos
                            size: self.size
                            radius: [dp(10)]
                    Label:
                        text: 'Smartwatch'
                        font_size: dp(20)
                        bold: True
                    Label:
                        text: '50.000.000 pontos'
                        font_size: dp(18)
                        color: 1, 0.8, 0, 1
                    Button:
                        text: 'Resgatar'
                        size_hint_y: None
                        height: dp(40)
                        on_press: root.redeem('4')
        Button:
            text: 'Voltar'
            size_hint_y: None
            height: dp(50)
            on_press: root.go_back()

<ProfileScreen>:
    name: 'profile'
    BoxLayout:
        orientation: 'vertical'
        padding: dp(20)
        spacing: dp(15)
        Label:
            text: 'Perfil'
            font_size: dp(28)
            bold: True
            size_hint_y: None
            height: dp(50)
        BoxLayout:
            orientation: 'vertical'
            spacing: dp(10)
            padding: dp(15)
            canvas.before:
                Color:
                    rgba: 0.15, 0.15, 0.2, 1
                RoundedRectangle:
                    pos: self.pos
                    size: self.size
                    radius: [dp(10)]
            Label:
                text: f'Nome: {root.user_name}'
                font_size: dp(18)
            Label:
                text: f'Email: {root.user_email}'
                font_size: dp(18)
            Label:
                text: f'ID: {root.user_id}'
                font_size: dp(18)
            Label:
                text: f'CPF: {root.user_cpf}'
                font_size: dp(18)
            Label:
                text: f'Total caminhado: {root.total_km:.2f} km'
                font_size: dp(18)
                color: 0, 0.8, 0, 1
        Button:
            text: 'Voltar'
            size_hint_y: None
            height: dp(50)
            on_press: root.go_back()
'''

if __name__ == '__main__':
    SoulUPApp().run()