import pandas as pd
import numpy as np
from sklearn.model_selection import train_test_split
from sklearn.ensemble import RandomForestClassifier
from sklearn.preprocessing import LabelEncoder
import joblib
import os
from datetime import datetime

class FlightDelayPredictor:
    def __init__(self):
        self.model = None
        self.label_encoders = {}
        self.feature_columns = [
            'month', 'day', 'weekday', 'hour', 'minute',
            'airline_encoded', 'origin_encoded', 'destination_encoded',
            'is_holiday', 'weather_encoded'
        ]
    
    def load_and_preprocess_data(self, data_path):
        """加载和预处理数据"""
        print("📥 加载航班数据...")
        
        if data_path.endswith('.xlsx'):
            df = pd.read_excel(data_path)
        else:
            df = pd.read_csv(data_path)
        
        print(f"  共加载 {len(df)} 条记录")
        
        # 数据预处理
        print("🔧 预处理数据...")
        
        # 1. 解析日期时间
        df['datetime'] = pd.to_datetime(df['航班日期'] + ' ' + df['计划起飞时间'])
        df['month'] = df['datetime'].dt.month
        df['day'] = df['datetime'].dt.day
        df['weekday'] = df['datetime'].dt.weekday
        df['hour'] = df['datetime'].dt.hour
        df['minute'] = df['datetime'].dt.minute
        
        # 2. 编码分类变量
        categorical_cols = ['航空公司', '出发机场', '到达机场', '天气状况']
        for col in categorical_cols:
            le = LabelEncoder()
            encoded_col = f"{col}_encoded"
            df[encoded_col] = le.fit_transform(df[col])
            self.label_encoders[col] = le
            
        # 3. 节假日编码
        df['is_holiday'] = (df['节假日'] == '是').astype(int)
        
        # 4. 创建目标变量（是否延误超过15分钟）
        df['is_delayed'] = (df['延误分钟'] > 15).astype(int)
        
        print(f"  延误航班比例: {df['is_delayed'].mean()*100:.1f}%")
        
        return df
    
    def train_model(self, df):
        """训练预测模型"""
        print("🤖 训练预测模型...")
        
        # 准备特征和目标
        X = df[self.feature_columns]
        y = df['is_delayed']
        
        # 划分训练集和测试集
        X_train, X_test, y_train, y_test = train_test_split(
            X, y, test_size=0.2, random_state=42
        )
        
        print(f"  训练集: {len(X_train)} 条")
        print(f"  测试集: {len(X_test)} 条")
        
        # 训练随机森林模型
        self.model = RandomForestClassifier(
            n_estimators=100,
            max_depth=10,
            random_state=42,
            n_jobs=-1
        )
        
        self.model.fit(X_train, y_train)
        
        # 评估模型
        train_score = self.model.score(X_train, y_train)
        test_score = self.model.score(X_test, y_test)
        
        print(f"  训练准确率: {train_score*100:.1f}%")
        print(f"  测试准确率: {test_score*100:.1f}%")
        
        return test_score
    
    def predict_single(self, flight_info):
        """预测单个航班"""
        if self.model is None:
            print("❌ 请先训练模型！")
            return None
        
        # 准备特征
        features = self.prepare_features(flight_info)
        
        if features is None:
            return None
        
        # 预测
        prediction = self.model.predict([features])[0]
        probability = self.model.predict_proba([features])[0][1]
        
        return {
            'prediction': int(prediction),
            'probability': float(probability),
            'features': features.tolist()
        }
    
    def prepare_features(self, flight_info):
        """准备特征向量"""
        try:
            # 解析日期时间
            date_obj = datetime.strptime(flight_info['departure_date'], '%Y-%m-%d')
            time_obj = datetime.strptime(flight_info['departure_time'], '%H:%M')
            
            features = [
                date_obj.month,                     # month
                date_obj.day,                       # day
                date_obj.weekday(),                 # weekday
                time_obj.hour,                      # hour
                time_obj.minute,                    # minute
            ]
            
            # 编码分类变量
            if '航空公司' in self.label_encoders:
                airline_code = flight_info.get('airline', 'CA')
                if airline_code in self.label_encoders['航空公司'].classes_:
                    features.append(self.label_encoders['航空公司'].transform([airline_code])[0])
                else:
                    features.append(0)  # 默认值
            
            if '出发机场' in self.label_encoders:
                origin = flight_info.get('origin', 'PEK').split('(')[-1].strip(')')
                if origin in self.label_encoders['出发机场'].classes_:
                    features.append(self.label_encoders['出发机场'].transform([origin])[0])
                else:
                    features.append(0)
            
            if '到达机场' in self.label_encoders:
                destination = flight_info.get('destination', 'PVG').split('(')[-1].strip(')')
                if destination in self.label_encoders['到达机场'].classes_:
                    features.append(self.label_encoders['到达机场'].transform([destination])[0])
                else:
                    features.append(0)
            
            # 节假日和天气（默认值）
            features.extend([0, 0])  # is_holiday, weather_encoded
            
            return np.array(features)
            
        except Exception as e:
            print(f"❌ 特征准备失败: {e}")
            return None
    
    def save_model(self, save_path='flight_delay_model.joblib'):
        """保存模型"""
        if self.model is None:
            print("❌ 没有模型可以保存")
            return
        
        joblib.dump({
            'model': self.model,
            'encoders': self.label_encoders,
            'feature_columns': self.feature_columns
        }, save_path)
        
        print(f"✅ 模型已保存到: {save_path}")
    
    def load_model(self, model_path='flight_delay_model.joblib'):
        """加载模型"""
        try:
            data = joblib.load(model_path)
            self.model = data['model']
            self.label_encoders = data['encoders']
            self.feature_columns = data['feature_columns']
            print("✅ 模型加载成功")
            return True
        except Exception as e:
            print(f"❌ 模型加载失败: {e}")
            return False

# 训练模型的脚本
if __name__ == '__main__':
    print("=" * 50)
    print("✈️ 航班延误预测模型训练")
    print("=" * 50)
    
    # 初始化预测器
    predictor = FlightDelayPredictor()
    
    # 数据路径（根据你的实际路径修改）
    data_path = os.path.join(os.path.dirname(__file__), '../data/flight_data_sample.xlsx')
    
    # 加载数据
    df = predictor.load_and_preprocess_data(data_path)
    
    # 训练模型
    accuracy = predictor.train_model(df)
    
    # 保存模型
    model_path = os.path.join(os.path.dirname(__file__), 'flight_delay_model.joblib')
    predictor.save_model(model_path)
    
    # 测试预测
    print("\n🧪 测试预测功能...")
    test_flight = {
        'departure_date': '2024-07-15',
        'departure_time': '18:30',
        'airline': 'CA',
        'origin': '北京首都(PEK)',
        'destination': '上海浦东(PVG)'
    }
    
    result = predictor.predict_single(test_flight)
    if result:
        print(f"  测试航班预测结果:")
        print(f"  是否延误: {'是' if result['prediction'] else '否'}")
        print(f"  延误概率: {result['probability']*100:.1f}%")
    
    print("\n✅ 模型训练完成！")