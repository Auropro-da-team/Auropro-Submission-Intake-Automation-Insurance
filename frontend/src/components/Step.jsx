import PropTypes from 'prop-types';
import { Check } from 'lucide-react';

export default function Step({ index, activeStep, label, description, completed, icon: Icon }) {
  const isActive = index === activeStep;
  const isCompleted = completed;

  return (
    <div className="flex-1 relative">
      {/* Connection Line */}
      {index < 3 && (
        <div className="absolute top-6 left-1/2 w-full h-px bg-gray-300 -z-10">
          <div 
            className={`h-full transition-all duration-500 ${
              isCompleted || (isActive && index < activeStep) ? 'bg-green-600' : 
              isActive ? 'bg-blue-600' : 'bg-gray-300'
            }`}
            style={{ width: isCompleted || activeStep > index ? '100%' : '0%' }}
          />
        </div>
      )}
      
      <div className="flex flex-col items-center text-center relative">
        {/* Step Circle */}
        <div
          className={`w-12 h-12 rounded-full flex items-center justify-center text-sm font-semibold transition-all duration-300 border-2 ${
            isCompleted
              ? 'bg-green-600 text-white border-green-600'
              : isActive
              ? 'bg-blue-600 text-white border-blue-600'
              : 'bg-white text-gray-500 border-gray-300'
          }`}
        >
          {isCompleted ? (
            <Check className="w-5 h-5" />
          ) : Icon ? (
            <Icon className="w-5 h-5" />
          ) : (
            index + 1
          )}
        </div>
        
        {/* Step Label */}
        <div className="mt-3 max-w-32">
          <p className={`text-sm font-semibold transition-colors ${
            isActive || isCompleted ? 'text-gray-900' : 'text-gray-600'
          }`}>
            {label}
          </p>
          <p className="text-xs text-gray-500 mt-1 leading-tight">
            {description}
          </p>
        </div>
      </div>
    </div>
  );
}

Step.propTypes = {
  index: PropTypes.number.isRequired,
  activeStep: PropTypes.number.isRequired,
  label: PropTypes.string.isRequired,
  description: PropTypes.string.isRequired,
  completed: PropTypes.bool.isRequired,
  icon: PropTypes.elementType,
};