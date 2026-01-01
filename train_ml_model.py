#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
机器学习模型训练脚本
训练航班延误预测模型
"""

import pandas as pd
import numpy as np
from sklearn.model_selection import train_test_split, cross_val_score
from sklearn.ensemble import RandomForestClassifier, GradientBoostingClassifier
from sklearn.preprocessing import LabelEncoder, StandardScaler
from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score, roc_auc_score
import joblib
import matplotlib.pyplot as plt
import seaborn as sns
from datetime import datetime
import warnings
warnings.filterwarnings('ignore')

class FlightDelayMLModel:
    """航班延误机器学习模型"""
    
    def __init__(self):
        self.model = None
        self.label_encoders = {}
        self.scaler = StandardScaler()
        self.feature_names = []
        
    def load_data(self, filepath='../data/flight_data_sample.xlsx'):
        """加载训练数据"""
        print(f"📥 加载数据: {filepath}")
        
        try:
            df = pd.read_excel(filepath)
            print(f"✅ 数据加载成功，共 {len(df)} 条记录")
            print(f"📋 数据列: {df.columns.tolist()}")
            
            return df
            
        except Exception as e:
            print(f"❌ 数据加载失败: {e}")
            # 生成模拟数据
            return self.generate_sample_data()
    
    def generate_sample_data(self, n_samples=5000):
        """生成模拟训练数据"""
        print(f"🔄 生成 {n_samples} 条模拟数据...")
        
        np.random.seed(42)
        
        # 航空公司
        airlines = ['CA', 'MU', 'CZ', 'HU', 'ZH', 'MF', 'HO', '9C', 'KN', 'GS']
        airline_weights = [0.18, 0.22, 0.20, 0.25, 0.15, 0.12, 0.14, 0.28, 0.20, 0.23]
        
        # 机场
        airports = ['PEK', 'PVG', 'CAN', 'SZX', 'CTU', 'CKG', 'XIY', 'HGH', 'NKG', 'TAO']
        
        # 天气
        weathers = ['晴', '多云', '小雨', '中雨', '大雨', '雾']
        weather_impact = {'晴': 0.0, '多云': 0.05, '小雨': 0.15, '中雨': 0.25, '大雨': 0.40, '雾': 0.30}
        
        data = []
        
        for i in range(n_samples):
            # 生成航班号
            airline = np.random.choice(airlines, p=np.array(airline_weights)/sum(airline_weights))
            flight_num = f"{airline}{np.random.randint(1000, 9999)}"
            
            # 生成航线
            origin = np.random.choice(airports)
            destination = np.random.choice([a for a in airports if a != origin])
            
            # 生成日期时间
            year = 2024
            month = np.random.randint(1, 13)
            day = np.random.randint(1, 29)
            hour = np.random.randint(0, 24)
            minute = np.random.choice([0, 15, 30, 45])
            
            date_str = f"{year}-{month:02d}-{day:02d}"
            time_str = f"{hour:02d}:{minute:02d}"
            
            # 生成天气
            weather = np.random.choice(weathers)
            
            # 生成延误（基于规则）
            base_delay_prob = 0.15
            
            # 航空公司延误率
            airline_idx = airlines.index(airline)
            base_delay_prob += airline_weights[airline_idx]
            
            # 时间因素
            if 7 <= hour <= 9 or 17 <= hour <= 19:  # 高峰时段
                base_delay_prob += 0.20
            elif 22 <= hour or hour <= 5:  # 夜间
                base_delay_prob -= 0.10
            
            # 日期因素
            if month in [1, 2, 7, 8, 10]:  # 节假日月份
                base_delay_prob += 0.15
            if month in [6, 7, 8] and weather in ['小雨', '中雨', '大雨', '雾']:  # 夏季恶劣天气
                base_delay_prob += 0.25
            
            # 机场因素
            busy_airports = ['PEK', 'PVG', 'CAN']
            if origin in busy_airports:
                base_delay_prob += 0.10
            if destination in busy_airports:
                base_delay_prob += 0.10
            
            # 天气影响
            base_delay_prob += weather_impact[weather]
            
            # 添加随机噪声
            base_delay_prob += np.random.uniform(-0.1, 0.1)
            base_delay_prob = max(0.05, min(0.95, base_delay_prob))
            
            # 确定是否延误（延误超过15分钟）
            is_delayed = 1 if base_delay_prob > 0.5 else 0
            
            # 计算延误分钟数
            if is_delayed:
                delay_minutes = int(base_delay_prob * 120)  # 最多120分钟
            else:
                delay_minutes = np.random.randint(0, 16)  # 0-15分钟
            
            data.append([
                date_str, airline, flight_num, origin, destination,
                time_str, weather, '否',  # 假设不是节假日
                delay_minutes, is_delayed
            ])
        
        df = pd.DataFrame(data, columns=[
            '航班日期', '航空公司', '航班号', '出发机场', '到达机场',
            '计划起飞时间', '天气状况', '节假日', '延误分钟', '是否延误'
        ])
        
        # 保存数据
        save_path = '../data/flight_data_ml_training.xlsx'
        df.to_excel(save_path, index=False)
        print(f"💾 模拟数据已保存到: {save_path}")
        
        return df
    
    def preprocess_data(self, df):
        """预处理数据"""
        print("🔧 预处理数据...")
        
        # 复制数据
        df_processed = df.copy()
        
        # 1. 解析日期时间
        df_processed['航班日期'] = pd.to_datetime(df_processed['航班日期'])
        df_processed['计划起飞时间'] = pd.to_datetime(df_processed['航班日期'].astype(str) + ' ' + df_processed['计划起飞时间'])
        
        # 2. 提取时间特征
        df_processed['year'] = df_processed['航班日期'].dt.year
        df_processed['month'] = df_processed['航班日期'].dt.month
        df_processed['day'] = df_processed['航班日期'].dt.day
        df_processed['weekday'] = df_processed['航班日期'].dt.weekday
        df_processed['hour'] = df_processed['计划起飞时间'].dt.hour
        df_processed['minute'] = df_processed['计划起飞时间'].dt.minute
        
        # 3. 编码分类变量
        categorical_cols = ['航空公司', '出发机场', '到达机场', '天气状况', '节假日']
        
        for col in categorical_cols:
            if col in df_processed.columns:
                le = LabelEncoder()
                df_processed[col + '_encoded'] = le.fit_transform(df_processed[col])
                self.label_encoders[col] = le
                print(f"  编码 {col}: {len(le.classes_)} 个类别")
        
        # 4. 创建特征
        df_processed['is_peak_hour'] = df_processed['hour'].apply(
            lambda x: 1 if (7 <= x <= 9) or (17 <= x <= 19) else 0
        )
        df_processed['is_night'] = df_processed['hour'].apply(
            lambda x: 1 if (22 <= x) or (x <= 5) else 0
        )
        df_processed['is_weekend'] = df_processed['weekday'].apply(
            lambda x: 1 if x >= 5 else 0
        )
        df_processed['is_holiday_season'] = df_processed['month'].apply(
            lambda x: 1 if x in [1, 2, 7, 8, 10] else 0
        )
        
        # 5. 选择特征列
        feature_cols = [
            'month', 'day', 'weekday', 'hour', 'minute',
            '航空公司_encoded', '出发机场_encoded', '到达机场_encoded',
            '天气状况_encoded', '节假日_encoded',
            'is_peak_hour', 'is_night', 'is_weekend', 'is_holiday_season'
        ]
        
        # 确保所有特征列都存在
        available_features = [col for col in feature_cols if col in df_processed.columns]
        self.feature_names = available_features
        
        print(f"📊 使用 {len(available_features)} 个特征")
        
        # 准备特征和目标
        X = df_processed[available_features]
        y = df_processed['是否延误']
        
        # 数据标准化
        X_scaled = self.scaler.fit_transform(X)
        
        print(f"✅ 数据预处理完成")
        print(f"  特征形状: {X.shape}")
        print(f"  延误比例: {y.mean():.2%}")
        
        return X_scaled, y, available_features
    
    def train_model(self, X, y, model_type='random_forest'):
        """训练模型"""
        print(f"🤖 训练{model_type}模型...")
        
        # 划分训练集和测试集
        X_train, X_test, y_train, y_test = train_test_split(
            X, y, test_size=0.2, random_state=42, stratify=y
        )
        
        print(f"  训练集: {X_train.shape[0]} 条")
        print(f"  测试集: {X_test.shape[0]} 条")
        
        # 选择模型
        if model_type == 'random_forest':
            model = RandomForestClassifier(
                n_estimators=100,
                max_depth=10,
                min_samples_split=5,
                min_samples_leaf=2,
                random_state=42,
                n_jobs=-1,
                class_weight='balanced'
            )
        elif model_type == 'gradient_boosting':
            model = GradientBoostingClassifier(
                n_estimators=100,
                learning_rate=0.1,
                max_depth=5,
                random_state=42
            )
        else:
            raise ValueError(f"未知模型类型: {model_type}")
        
        # 训练模型
        model.fit(X_train, y_train)
        
        # 评估模型
        train_pred = model.predict(X_train)
        test_pred = model.predict(X_test)
        test_proba = model.predict_proba(X_test)[:, 1]
        
        metrics = {
            'accuracy': accuracy_score(y_test, test_pred),
            'precision': precision_score(y_test, test_pred),
            'recall': recall_score(y_test, test_pred),
            'f1': f1_score(y_test, test_pred),
            'roc_auc': roc_auc_score(y_test, test_proba),
            'train_accuracy': accuracy_score(y_train, train_pred)
        }
        
        print("📈 模型性能:")
        print(f"  训练准确率: {metrics['train_accuracy']:.3f}")
        print(f"  测试准确率: {metrics['accuracy']:.3f}")
        print(f"  精确率: {metrics['precision']:.3f}")
        print(f"  召回率: {metrics['recall']:.3f}")
        print(f"  F1分数: {metrics['f1']:.3f}")
        print(f"  ROC AUC: {metrics['roc_auc']:.3f}")
        
        # 交叉验证
        cv_scores = cross_val_score(model, X, y, cv=5, scoring='accuracy')
        print(f"  交叉验证准确率: {cv_scores.mean():.3f} (±{cv_scores.std():.3f})")
        
        self.model = model
        return model, metrics
    
    def analyze_features(self, model, feature_names):
        """分析特征重要性"""
        if hasattr(model, 'feature_importances_'):
            print("🔍 特征重要性分析:")
            
            importances = model.feature_importances_
            indices = np.argsort(importances)[::-1]
            
            # 打印最重要的10个特征
            print("  排名前10的特征:")
            for i in range(min(10, len(feature_names))):
                idx = indices[i]
                print(f"    {i+1:2d}. {feature_names[idx]:25s} {importances[idx]:.4f}")
            
            # 创建特征重要性图
            plt.figure(figsize=(10, 6))
            plt.title("特征重要性")
            plt.bar(range(10), importances[indices[:10]])
            plt.xticks(range(10), [feature_names[i] for i in indices[:10]], rotation=45, ha='right')
            plt.tight_layout()
            
            # 保存图片
            plt.savefig('../models/feature_importance.png', dpi=100)
            print("💾 特征重要性图已保存")
            
            return dict(zip(feature_names, importances))
        else:
            print("⚠️  该模型不支持特征重要性分析")
            return {}
    
    def save_model(self, save_dir='../models'):
        """保存模型"""
        if self.model is None:
            print("❌ 没有模型可以保存")
            return False
        
        try:
            # 确保目录存在
            import os
            os.makedirs(save_dir, exist_ok=True)
            
            # 保存模型
            model_path = os.path.join(save_dir, 'flight_delay_model.pkl')
            joblib.dump(self.model, model_path)
            
            # 保存编码器
            encoder_path = os.path.join(save_dir, 'feature_encoder.pkl')
            encoder_data = {
                'label_encoders': self.label_encoders,
                'scaler': self.scaler,
                'feature_names': self.feature_names
            }
            joblib.dump(encoder_data, encoder_path)
            
            # 保存特征列表
            features_path = os.path.join(save_dir, 'model_features.txt')
            with open(features_path, 'w', encoding='utf-8') as f:
                f.write("模型特征列表:\n")
                f.write("="*50 + "\n")
                for i, feature in enumerate(self.feature_names, 1):
                    f.write(f"{i:2d}. {feature}\n")
            
            print(f"✅ 模型已保存到: {model_path}")
            print(f"✅ 编码器已保存到: {encoder_path}")
            print(f"✅ 特征列表已保存到: {features_path}")
            
            return True
            
        except Exception as e:
            print(f"❌ 保存模型失败: {e}")
            return False
    
    def load_model(self, model_path='../models/flight_delay_model.pkl', 
                  encoder_path='../models/feature_encoder.pkl'):
        """加载模型"""
        try:
            self.model = joblib.load(model_path)
            
            encoder_data = joblib.load(encoder_path)
            self.label_encoders = encoder_data['label_encoders']
            self.scaler = encoder_data['scaler']
            self.feature_names = encoder_data['feature_names']
            
            print("✅ 模型加载成功")
            return True
            
        except Exception as e:
            print(f"❌ 加载模型失败: {e}")
            return False
    
    def predict(self, flight_info):
        """使用模型进行预测"""
        if self.model is None:
            print("❌ 模型未加载")
            return None
        
        try:
            # 准备特征
            features = self._prepare_prediction_features(flight_info)
            
            # 预测
            prediction = self.model.predict([features])[0]
            probability = self.model.predict_proba([features])[0][1]
            
            return {
                'prediction': int(prediction),
                'probability': float(probability),
                'features_used': dict(zip(self.feature_names, features))
            }
            
        except Exception as e:
            print(f"❌ 预测失败: {e}")
            return None
    
    def _prepare_prediction_features(self, flight_info):
        """为预测准备特征"""
        # 解析航班信息
        departure_date = flight_info.get('departure_date', '2024-01-01')
        departure_time = flight_info.get('departure_time', '12:00')
        airline = flight_info.get('airline', 'CA')
        origin = flight_info.get('origin', 'PEK')
        destination = flight_info.get('destination', 'PVG')
        
        # 解析日期时间
        dt = datetime.strptime(f"{departure_date} {departure_time}", '%Y-%m-%d %H:%M')
        
        # 创建特征字典
        feature_dict = {
            'month': dt.month,
            'day': dt.day,
            'weekday': dt.weekday(),
            'hour': dt.hour,
            'minute': dt.minute
        }
        
        # 编码分类变量
        for col, encoder in self.label_encoders.items():
            if col == '航空公司':
                value = airline if airline in encoder.classes_ else encoder.classes_[0]
                feature_dict['航空公司_encoded'] = encoder.transform([value])[0]
            elif col == '出发机场':
                value = origin if origin in encoder.classes_ else encoder.classes_[0]
                feature_dict['出发机场_encoded'] = encoder.transform([value])[0]
            elif col == '到达机场':
                value = destination if destination in encoder.classes_ else encoder.classes_[0]
                feature_dict['到达机场_encoded'] = encoder.transform([value])[0]
            else:
                # 使用默认值
                feature_dict[f'{col}_encoded'] = 0
        
        # 添加衍生特征
        feature_dict['is_peak_hour'] = 1 if (7 <= dt.hour <= 9) or (17 <= dt.hour <= 19) else 0
        feature_dict['is_night'] = 1 if (22 <= dt.hour) or (dt.hour <= 5) else 0
        feature_dict['is_weekend'] = 1 if dt.weekday() >= 5 else 0
        feature_dict['is_holiday_season'] = 1 if dt.month in [1, 2, 7, 8, 10] else 0
        
        # 转换为特征数组（按照特征名称的顺序）
        features = []
        for feature_name in self.feature_names:
            if feature_name in feature_dict:
                features.append(feature_dict[feature_name])
            else:
                features.append(0)  # 默认值
        
        # 标准化
        features_scaled = self.scaler.transform([features])[0]
        
        return features_scaled

def main():
    """主函数"""
    print("="*60)
    print("✈️ 航班延误机器学习模型训练")
    print("="*60)
    
    # 初始化模型
    ml_model = FlightDelayMLModel()
    
    # 1. 加载数据
    df = ml_model.load_data('../data/flight_data_sample.xlsx')
    
    # 2. 预处理数据
    X, y, feature_names = ml_model.preprocess_data(df)
    
    # 3. 训练模型
    model, metrics = ml_model.train_model(X, y, model_type='random_forest')
    
    # 4. 分析特征重要性
    ml_model.analyze_features(model, feature_names)
    
    # 5. 保存模型
    ml_model.save_model()
    
    # 6. 测试预测
    print("\n🧪 测试模型预测:")
    test_cases = [
        {
            'airline': 'CA',
            'flight_number': 'CA1234',
            'origin': 'PEK',
            'destination': 'PVG',
            'departure_date': '2024-07-15',
            'departure_time': '18:30'
        },
        {
            'airline': 'MU',
            'flight_number': 'MU5678',
            'origin': 'PVG',
            'destination': 'CAN',
            'departure_date': '2024-01-20',
            'departure_time': '08:00'
        }
    ]
    
    for i, test_case in enumerate(test_cases, 1):
        print(f"\n  测试用例 {i}:")
        print(f"    航班: {test_case['airline']}{test_case['flight_number']}")
        print(f"    航线: {test_case['origin']} → {test_case['destination']}")
        print(f"    时间: {test_case['departure_date']} {test_case['departure_time']}")
        
        result = ml_model.predict(test_case)
        if result:
            print(f"    预测结果: {'延误' if result['prediction'] else '准点'}")
            print(f"    延误概率: {result['probability']:.1%}")
    
    print("\n" + "="*60)
    print("✅ 模型训练完成！")
    print("="*60)

if __name__ == '__main__':
    main()