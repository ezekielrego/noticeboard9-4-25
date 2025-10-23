import React from 'react';
import {
  Modal,
  View,
  Text,
  StyleSheet,
  TouchableOpacity,
  Linking,
  Alert,
  Image,
} from 'react-native';

const UpdateModal = ({ visible, update, onClose, onUpdate }) => {
  const handleUpdate = () => {
    if (update?.downloadUrl) {
      Linking.openURL(update.downloadUrl).catch(() => {
        Alert.alert('Error', 'Could not open the download link');
      });
    }
    onUpdate?.();
  };

  const handleClose = () => {
    if (update?.isRequired) {
      // For required updates, show alert that they can't close
      Alert.alert(
        'Update Required',
        'This update is required to continue using the app.',
        [{ text: 'OK' }]
      );
      return;
    }
    onClose?.();
  };

  return (
    <Modal
      visible={visible}
      transparent={true}
      animationType="fade"
      onRequestClose={handleClose}
    >
      <View style={styles.overlay}>
        <View style={styles.modalContainer}>
          {!update?.isRequired && (
            <TouchableOpacity onPress={handleClose} style={styles.closeButton}>
              <Text style={styles.closeButtonText}>✕</Text>
            </TouchableOpacity>
          )}
          
          <View style={styles.header}>
            <View style={styles.appInfo}>
              <Image 
                source={require('../../assets/icon2.png')} 
                style={styles.icon}
                resizeMode="contain"
              />
              <View style={styles.appDetails}>
                <Text style={styles.title}>{update?.title || 'NoticeBoard Update'}</Text>
                <Text style={styles.subtitle}>New version available</Text>
                <Text style={styles.developer}>© Pavwell Excell Solutions</Text>
              </View>
            </View>
          </View>
          
          <View style={styles.statsContainer}>
            <View style={styles.statItem}>
              <Text style={styles.statValue}>4.5+★</Text>
              <Text style={styles.statLabel}>Rating</Text>
            </View>
            <View style={styles.statDivider} />
            <View style={styles.statItem}>
              <Text style={styles.statValue}>v{update?.version || '1.0.1'}</Text>
              <Text style={styles.statLabel}>Version</Text>
            </View>
            <View style={styles.statDivider} />
            <View style={styles.statItem}>
              <Text style={styles.statValue}>Free</Text>
              <Text style={styles.statLabel}>Price</Text>
            </View>
          </View>
          
          <View style={styles.content}>
            <Text style={styles.message}>
              {update?.update?.message || update?.message || 'A new version of NoticeBoard is available with improved features and bug fixes.'}
            </Text>
          </View>
          
          <View style={styles.buttonContainer}>
            <TouchableOpacity
              style={[styles.button, styles.updateButton]}
              onPress={handleUpdate}
            >
              <Text style={styles.updateButtonText}>Update</Text>
            </TouchableOpacity>
            
            {!update?.isRequired && (
              <TouchableOpacity
                style={[styles.button, styles.laterButton]}
                onPress={handleClose}
              >
                <Text style={styles.laterButtonText}>Later</Text>
              </TouchableOpacity>
            )}
          </View>
        </View>
      </View>
    </Modal>
  );
};

const styles = StyleSheet.create({
  overlay: {
    flex: 1,
    backgroundColor: 'rgba(0, 0, 0, 0.8)',
    justifyContent: 'center',
    alignItems: 'center',
  },
  modalContainer: {
    backgroundColor: '#1a1a1a',
    borderRadius: 16,
    padding: 20,
    margin: 20,
    minWidth: 340,
    maxWidth: 400,
    shadowColor: '#000',
    shadowOffset: {
      width: 0,
      height: 8,
    },
    shadowOpacity: 0.5,
    shadowRadius: 16,
    elevation: 20,
  },
  header: {
    marginBottom: 16,
  },
  appInfo: {
    flexDirection: 'row',
    alignItems: 'flex-start',
  },
  icon: {
    width: 64,
    height: 64,
    borderRadius: 12,
    marginRight: 16,
  },
  appDetails: {
    flex: 1,
    justifyContent: 'flex-start',
  },
  title: {
    fontSize: 18,
    fontWeight: '600',
    color: '#ffffff',
    marginBottom: 4,
  },
  subtitle: {
    fontSize: 16,
    fontWeight: '400',
    color: '#ffffff',
    marginBottom: 4,
  },
  developer: {
    fontSize: 14,
    fontWeight: '400',
    color: '#8e8e93',
  },
  statsContainer: {
    flexDirection: 'row',
    alignItems: 'center',
    marginBottom: 16,
    paddingVertical: 12,
    borderTopWidth: 1,
    borderBottomWidth: 1,
    borderColor: '#333333',
  },
  statItem: {
    flex: 1,
    alignItems: 'center',
  },
  statValue: {
    fontSize: 16,
    fontWeight: '600',
    color: '#ffffff',
    marginBottom: 2,
  },
  statLabel: {
    fontSize: 12,
    fontWeight: '400',
    color: '#8e8e93',
  },
  statDivider: {
    width: 1,
    height: 40,
    backgroundColor: '#333333',
    marginHorizontal: 8,
  },
  closeButton: {
    position: 'absolute',
    top: 12,
    right: 12,
    width: 32,
    height: 32,
    borderRadius: 16,
    backgroundColor: 'rgba(255, 255, 255, 0.1)',
    justifyContent: 'center',
    alignItems: 'center',
  },
  closeButtonText: {
    fontSize: 16,
    color: '#ffffff',
    fontWeight: 'bold',
  },
  content: {
    marginBottom: 20,
  },
  message: {
    fontSize: 15,
    color: '#ffffff',
    lineHeight: 22,
    textAlign: 'left',
  },
  buttonContainer: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    gap: 12,
  },
  button: {
    flex: 1,
    paddingVertical: 14,
    paddingHorizontal: 20,
    borderRadius: 8,
    alignItems: 'center',
  },
  updateButton: {
    backgroundColor: '#4285f4',
  },
  updateButtonText: {
    color: '#ffffff',
    fontSize: 16,
    fontWeight: '600',
  },
  laterButton: {
    backgroundColor: 'transparent',
    borderWidth: 1,
    borderColor: '#333333',
  },
  laterButtonText: {
    color: '#8e8e93',
    fontSize: 16,
    fontWeight: '600',
  },
});

export default UpdateModal;
